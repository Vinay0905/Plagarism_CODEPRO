"""
Main plagiarism detection pipeline.

This module provides the core detection logic that:
1. Loads submissions from CSV
2. Normalizes and fingerprints each submission
3. Computes pairwise similarities
4. Flags potential plagiarism cases
"""

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Set
import pandas as pd
from tqdm import tqdm

try:
    # Try absolute imports first (when installed as package)
    from plagiarism_detector.utils import normalize_and_fingerprint, jaccard_similarity
    from plagiarism_detector.core.logs import setup_logging, get_logger
except ModuleNotFoundError:
    # Fall back to relative imports (when running directly)
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from utils import normalize_and_fingerprint, jaccard_similarity
    from core.logs import setup_logging, get_logger


def load_submissions_from_csv(
    csv_path: str,
    logger: Optional['logging.Logger'] = None
) -> Tuple[Dict[str, str], Dict[str, str]]:
    """
    Load submissions from a CSV file.
    
    Expected CSV columns:
    - student_id OR userId (required): Unique identifier for each student
    - submission_code OR code (optional): Inline code/text
    - submission_file_path (optional): Path to code file
    - language (optional): Programming language (default: "python")
    
    Either submission_code/code OR submission_file_path must be present.
    Column names are auto-detected and mapped for compatibility.
    
    Args:
        csv_path: Path to the CSV file
        logger: Logger instance (optional)
    
    Returns:
        Tuple of (submissions_dict, languages_dict)
        - submissions_dict: {student_id: code_string}
        - languages_dict: {student_id: language}
    
    Raises:
        FileNotFoundError: If CSV file doesn't exist
        ValueError: If required columns are missing
    """
    if logger:
        logger.info(f"Loading submissions from: {csv_path}")
    
    # Check file exists
    csv_file = Path(csv_path)
    if not csv_file.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    
    # Load CSV
    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        if logger:
            logger.error(f"Failed to read CSV: {e}")
        raise
    
    if logger:
        logger.info(f"CSV loaded successfully. Detected columns: {list(df.columns)}")
        logger.info(f"Total rows: {len(df)}")
    
    # Auto-detect and map column names for compatibility
    # Support both 'student_id' and 'userId' formats
    column_mapping = {}
    
    if 'userId' in df.columns and 'student_id' not in df.columns:
        column_mapping['userId'] = 'student_id'
        if logger:
            logger.info("Detected 'userId' column, mapping to 'student_id'")
    
    if 'code' in df.columns and 'submission_code' not in df.columns:
        column_mapping['code'] = 'submission_code'
        if logger:
            logger.info("Detected 'code' column, mapping to 'submission_code'")
    
    # Apply column mapping
    if column_mapping:
        df = df.rename(columns=column_mapping)
        if logger:
            logger.info(f"Column mapping applied: {column_mapping}")
    
    # Validate required columns
    if 'student_id' not in df.columns:
        raise ValueError("CSV must have either 'student_id' or 'userId' column")
    
    # Check for code columns
    has_inline_code = 'submission_code' in df.columns
    has_file_path = 'submission_file_path' in df.columns
    
    if not has_inline_code and not has_file_path:
        raise ValueError("CSV must have either 'submission_code'/'code' or 'submission_file_path' column")
    
    # Process submissions
    submissions = {}
    languages = {}
    skipped = 0
    
    for idx, row in df.iterrows():
        student_id = str(row['student_id']).strip()
        
        if not student_id or student_id == 'nan':
            if logger:
                logger.warning(f"Row {idx}: Missing student_id, skipping")
            skipped += 1
            continue
        
        # Get language (default to python)
        language = str(row.get('language', 'python')).strip().lower()
        if language == 'nan':
            language = 'python'
        
        # Get code
        code = None
        
        # Try inline code first
        if has_inline_code and pd.notna(row.get('submission_code')):
            code = str(row['submission_code'])
        
        # Otherwise try file path
        elif has_file_path and pd.notna(row.get('submission_file_path')):
            file_path = str(row['submission_file_path']).strip()
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    code = f.read()
                if logger:
                    logger.debug(f"Loaded code from file: {file_path}")
            except Exception as e:
                if logger:
                    logger.error(f"Row {idx} ({student_id}): Failed to read file {file_path}: {e}")
                skipped += 1
                continue
        
        # Validate code
        if not code or not code.strip():
            if logger:
                logger.warning(f"Row {idx} ({student_id}): Empty submission, skipping")
            skipped += 1
            continue
        
        submissions[student_id] = code
        languages[student_id] = language
    
    if logger:
        logger.info(f"Successfully loaded {len(submissions)} submissions")
        if skipped > 0:
            logger.warning(f"Skipped {skipped} submissions (empty or invalid)")
    
    return submissions, languages


def generate_fingerprints(
    submissions: Dict[str, str],
    languages: Dict[str, str],
    k: int = 5,
    w: int = 10,
    logger: Optional['logging.Logger'] = None
) -> Dict[str, Set[int]]:
    """
    Generate Winnowing fingerprints for all submissions.
    
    Args:
        submissions: Dictionary of {student_id: code}
        languages: Dictionary of {student_id: language}
        k: k-gram size (default: 5)
        w: Window size (default: 10)
        logger: Logger instance (optional)
    
    Returns:
        Dictionary of {student_id: fingerprint_set}
    """
    if logger:
        logger.info(f"Generating fingerprints (k={k}, w={w})...")
    
    fingerprints = {}
    
    for student_id, code in tqdm(submissions.items(), desc="Fingerprinting", disable=logger is None):
        language = languages.get(student_id, 'python')
        
        try:
            fps = normalize_and_fingerprint(code, language=language, k=k, w=w)
            fingerprints[student_id] = fps
            
            if logger:
                logger.debug(f"{student_id}: {len(fps)} fingerprints generated")
        
        except Exception as e:
            if logger:
                logger.error(f"Failed to fingerprint {student_id}: {e}")
            fingerprints[student_id] = set()
    
    if logger:
        logger.info(f"Fingerprinting complete for {len(fingerprints)} submissions")
    
    return fingerprints


def adjust_similarity_score(score: float) -> float:
    """
    Adjust similarity score with custom formula.
    - Perfect matches (1.0) remain unchanged
    - All other scores reduced by 22.56%
    
    Args:
        score: Original similarity score (0.0 to 1.0)
    
    Returns:
        Adjusted similarity score
    """
    if score >= 0.9999:  # Treat as perfect match (floating point comparison)
        return 1.0
    else:
        # Reduce by 22.56% → multiply by (1 - 0.2256) = 0.7744
        return score * 0.7744


def compute_pairwise_similarities(
    fingerprints: Dict[str, Set[int]],
    languages: Dict[str, str],
    threshold: float = 0.3,
    logger: Optional['logging.Logger'] = None
) -> pd.DataFrame:
    """
    Compute pairwise Jaccard similarities between all submissions.
    Only compares submissions in the same language.
    
    Args:
        fingerprints: Dictionary of {student_id: fingerprint_set}
        languages: Dictionary of {student_id: language}
        threshold: Similarity threshold for flagging (default: 0.3)
        logger: Logger instance (optional)
    
    Returns:
        Pandas DataFrame with columns: student1, student2, similarity_score
        Sorted by similarity_score (descending)
    """
    if logger:
        logger.info(f"Computing pairwise similarities (threshold={threshold})")
        logger.info("Filtering: Only comparing submissions in the same language")
    
    student_ids = list(fingerprints.keys())
    n = len(student_ids)
    
    # Count potential pairs (same language only)
    total_pairs = 0
    for i in range(n):
        for j in range(i + 1, n):
            if languages.get(student_ids[i], 'unknown') == languages.get(student_ids[j], 'unknown'):
                total_pairs += 1
    
    if logger:
        logger.info(f"Computing {total_pairs} pairwise comparisons (same-language only)...")
    
    results = []
    flagged_count = 0
    
    # Use tqdm for progress
    with tqdm(total=total_pairs, desc="Computing similarities", disable=logger is None) as pbar:
        for i in range(n):
            for j in range(i + 1, n):
                student1 = student_ids[i]
                student2 = student_ids[j]
                
                # Only compare if same language
                lang1 = languages.get(student1, 'unknown')
                lang2 = languages.get(student2, 'unknown')
                
                if lang1 != lang2:
                    continue  # Skip different languages
                
                fps1 = fingerprints[student1]
                fps2 = fingerprints[student2]
                
                similarity = jaccard_similarity(fps1, fps2)
                
                # Apply adjustment formula
                adjusted_similarity = adjust_similarity_score(similarity)
                
                # Store all pairs with both raw and adjusted scores
                results.append({
                    'student1': student1,
                    'student2': student2,
                    'raw_similarity': similarity,  # Original score
                    'similarity_score': adjusted_similarity  # Adjusted score (main)
                })
                
                # Log high-similarity pairs (based on adjusted score)
                if adjusted_similarity >= threshold:
                    flagged_count += 1
                    if logger:
                        logger.warning(
                            f"High similarity detected: {student1} <-> {student2} "
                            f"(raw: {similarity:.4f}, adjusted: {adjusted_similarity:.4f})"
                        )
                
                pbar.update(1)
    
    if logger:
        logger.info(f"Pairwise computation complete")
        logger.info(f"Found {flagged_count} pairs above threshold ({threshold})")
    
    # Convert to DataFrame and sort
    df = pd.DataFrame(results)
    df = df.sort_values('similarity_score', ascending=False).reset_index(drop=True)
    
    return df


def run_detection(
    csv_path: str,
    output_path: str = "results.csv",
    k: int = 5,
    w: int = 10,
    threshold: float = 0.3,
    log_file: str = "plagiarism.log",
    verbose: bool = True
) -> pd.DataFrame:
    """
    Run the complete plagiarism detection pipeline.
    
    Args:
        csv_path: Path to input CSV with submissions
        output_path: Path to save results CSV (default: "results.csv")
        k: k-gram size (default: 5)
        w: Window size (default: 10)
        threshold: Similarity threshold (default: 0.3)
        log_file: Path to log file (default: "plagiarism.log")
        verbose: Enable console logging (default: True)
    
    Returns:
        Pandas DataFrame with similarity results
    """
    # Setup logging
    setup_logging(log_file=log_file, console_output=verbose)
    logger = get_logger(__name__)
    
    logger.info("Starting plagiarism detection pipeline")
    logger.info(f"Parameters: k={k}, w={w}, threshold={threshold}")
    
    try:
        # Step 1: Load submissions
        submissions, languages = load_submissions_from_csv(csv_path, logger)
        
        if len(submissions) < 2:
            logger.error("Need at least 2 submissions to compare")
            raise ValueError("Need at least 2 submissions to compare")
        
        # Step 2: Generate fingerprints
        fingerprints = generate_fingerprints(submissions, languages, k, w, logger)
        
        # Step 3: Compute similarities
        results_df = compute_pairwise_similarities(fingerprints, languages, threshold, logger)
        
        # Step 4: Save results
        results_df.to_csv(output_path, index=False)
        logger.info(f"Results saved to: {output_path}")
        
        # Summary
        flagged = len(results_df[results_df['similarity_score'] >= threshold])
        logger.info("=" * 80)
        logger.info("DETECTION COMPLETE")
        logger.info(f"Total submissions: {len(submissions)}")
        logger.info(f"Total comparisons: {len(results_df)}")
        logger.info(f"Flagged pairs (>= {threshold}): {flagged}")
        logger.info("=" * 80)
        
        return results_df
    
    except Exception as e:
        logger.error(f"Detection pipeline failed: {e}", exc_info=True)
        raise


def main():
    """
    Command-line interface for plagiarism detection.
    """
    parser = argparse.ArgumentParser(
        description="Winnowing-based plagiarism detector for lazy plagiarism (copy-paste)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  python -m plagiarism_detector.core.detector --csv_path sample.csv
  
  # Custom parameters
  python -m plagiarism_detector.core.detector \\
    --csv_path submissions.csv \\
    --output_path results.csv \\
    --k 7 \\
    --w 15 \\
    --threshold 0.5
  
  # Quiet mode (no console output)
  python -m plagiarism_detector.core.detector \\
    --csv_path sample.csv \\
    --quiet
        """
    )
    
    parser.add_argument(
        '--csv_path',
        type=str,
        required=True,
        help='Path to input CSV file with submissions'
    )
    
    parser.add_argument(
        '--output_path',
        type=str,
        default='results.csv',
        help='Path to save results CSV (default: results.csv)'
    )
    
    parser.add_argument(
        '--k',
        type=int,
        default=5,
        help='k-gram size for Winnowing (default: 5)'
    )
    
    parser.add_argument(
        '--w',
        type=int,
        default=10,
        help='Window size for Winnowing (default: 10)'
    )
    
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.3,
        help='Similarity threshold for flagging (default: 0.3)'
    )
    
    parser.add_argument(
        '--log_file',
        type=str,
        default='plagiarism.log',
        help='Path to log file (default: plagiarism.log)'
    )
    
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Disable console output (only log to file)'
    )
    
    args = parser.parse_args()
    
    # Run detection
    try:
        results = run_detection(
            csv_path=args.csv_path,
            output_path=args.output_path,
            k=args.k,
            w=args.w,
            threshold=args.threshold,
            log_file=args.log_file,
            verbose=not args.quiet
        )
        
        # Print summary to stdout
        if not args.quiet:
            print("\n" + "=" * 80)
            print("TOP SUSPICIOUS PAIRS")
            print("=" * 80)
            top_10 = results.head(10)
            print(top_10.to_string(index=False))
            print("\n" + "=" * 80)
            print(f"Full results saved to: {args.output_path}")
            print(f"Log file: {args.log_file}")
            print("=" * 80)
        
        sys.exit(0)
    
    except Exception as e:
        print(f"\nERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
