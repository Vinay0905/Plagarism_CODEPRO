"""
Plagiarism Detector - Streamlit Web Interface

Features:
- CSV upload for submissions
- Configurable detection parameters
- Interactive results display
- Code comparison viewer
- PDF report generation
- Network graph visualization
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import tempfile
from pathlib import Path
import sys

# Import core modules
from core.detector import run_detection, load_submissions_from_csv
from core.logs import setup_logging
from core.report_generator import generate_pdf_report
from utils.graph_utils import (
    build_plagiarism_graph,
    detect_clusters,
    create_interactive_plot,
    get_cluster_summary,
    identify_high_risk_students
)


# Page configuration
st.set_page_config(
    page_title="Plagiarism Detector",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Title
st.title("🔍 Plagiarism Detector - Winnowing Algorithm")
st.markdown("**MOSS-style lazy plagiarism detection using code fingerprinting**")

# Sidebar - Controls
st.sidebar.header("⚙️ Configuration")

# File uploader
uploaded_file = st.sidebar.file_uploader(
    "Upload CSV File",
    type=["csv"],
    help="Upload a CSV file with columns: student_id/userId, submission_code/code, language"
)

# Parameters
st.sidebar.subheader("Winnowing Parameters")
k = st.sidebar.slider(
    "k-gram size (k)",
    min_value=1,
    max_value=20,
    value=5,
    help="Size of k-grams for fingerprinting"
)

w = st.sidebar.slider(
    "Window size (w)",
    min_value=5,
    max_value=50,
    value=10,
    help="Window size for selecting minimum fingerprints"
)

threshold = st.sidebar.number_input(
    "Similarity threshold",
    min_value=0.0,
    max_value=1.0,
    value=0.3,
    step=0.05,
    help="Minimum similarity score to flag as potential plagiarism"
)

# Optional project name
project_name = st.sidebar.text_input(
    "Project Name (optional)",
    value="",
    placeholder="e.g. Assignment 1"
)

# Run button
run_detection_button = st.sidebar.button("🚀 Run Detection", type="primary", use_container_width=True)

# Log viewer in sidebar
with st.sidebar.expander("📄 View Recent Logs"):
    if st.button("Refresh Logs"):
        st.rerun()
    
    log_file = Path("plagiarism.log")
    if log_file.exists():
        with open(log_file, 'r') as f:
            logs = f.readlines()
            recent_logs = ''.join(logs[-50:])  # Last 50 lines
            st.code(recent_logs, language="log")
    else:
        st.info("No log file found yet")

# Test runner in sidebar
with st.sidebar.expander("🧪 Run Unit Tests"):
    if st.button("Run Tests", use_container_width=True):
        with st.spinner("Running tests..."):
            try:
                result = subprocess.run(
                    ["python3", "-m", "pytest", "tests/test_winnow.py", "-v"],
                    capture_output=True,
                    text=True,
                    cwd=Path(__file__).parent
                )
                
                st.text("Test Results:")
                st.code(result.stdout, language="text")
                
                if result.returncode == 0:
                    st.success("✅ All tests passed!")
                else:
                    st.error("❌ Some tests failed")
                    st.code(result.stderr, language="text")
            except Exception as e:
                st.error(f"Failed to run tests: {e}")

# Main area
# Initialize session state
if 'detection_run' not in st.session_state:
    st.session_state.detection_run = False
if 'results_df' not in st.session_state:
    st.session_state.results_df = None
if 'temp_csv_path' not in st.session_state:
    st.session_state.temp_csv_path = None

# Handle run button click
if run_detection_button and uploaded_file:
    st.session_state.detection_run = True

# Determine what to show
if uploaded_file is None:
    # No file uploaded - show instructions
    st.session_state.detection_run = False
    st.session_state.results_df = None
    
    st.header("📚 How to Use")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("1️⃣ Prepare Your CSV")
        st.markdown("""
        Your CSV file should have these columns:
        - `student_id` or `userId` (required)
        - `submission_code` or `code` (required)
        - `language` (optional, default: python)
        
        **Example:**
        ```csv
        student_id,submission_code,language
        student_a,"def add(a,b): return a+b",python
        student_b,"def add(x,y): return x+y",python
        ```
        """)
    
    with col2:
        st.subheader("2️⃣ Configure Parameters")
        st.markdown("""
        - **k-gram size (k)**: Larger = more specific matching
        - **Window size (w)**: Larger = fewer fingerprints
        - **Threshold**: Higher = stricter plagiarism detection
        
        **Recommended:**
        - Small assignments: k=5, w=10, threshold=0.5
        - Large projects: k=7, w=15, threshold=0.7
        """)
    
    st.subheader("3️⃣ Example Files")
    
    # Show available example files
    sample_path = Path(__file__).parent / "sample.csv"
    data_path = Path(__file__).parent / "data" / "plag_test_2-trapping.csv"
    
    example_col1, example_col2 = st.columns(2)
    
    with example_col1:
        if sample_path.exists():
            st.info(f"📁 Sample file available: `sample.csv`")
            with open(sample_path, 'r') as f:
                st.code(f.read(), language="csv")
    
    with example_col2:
        if data_path.exists():
            st.info(f"📁 Your data file: `data/plag_test_2-trapping.csv` ({data_path.stat().st_size // 1024} KB)")

elif uploaded_file and st.session_state.detection_run:
    # Detection has been run (or is running) - show results
    st.header(f"🔍 Detection Results{f' - {project_name}' if project_name else ''}")
    
    # Save uploaded file to temp location (only if not already saved)
    if st.session_state.temp_csv_path is None:
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as tmp:
            tmp.write(uploaded_file.getvalue().decode('utf-8'))
            st.session_state.temp_csv_path = tmp.name
    
    temp_csv_path = st.session_state.temp_csv_path
    
    try:
        # Only run detection if not already done
        if st.session_state.results_df is None:
            with st.spinner("Running plagiarism detection..."):
                # Run detection
                results_df = run_detection(
                    csv_path=temp_csv_path,
                    output_path="streamlit_results.csv",
                    k=k,
                    w=w,
                    threshold=threshold,
                    log_file="plagiarism.log",
                    verbose=False
                )
                st.session_state.results_df = results_df
        else:
            results_df = st.session_state.results_df
        
        # Summary stats
        st.success("✅ Detection complete!")
        
        col1, col2, col3, col4 = st.columns(4)
        
        # Load submissions to get count
        submissions, _ = load_submissions_from_csv(temp_csv_path)
        total_submissions = len(submissions)
        total_comparisons = total_submissions * (total_submissions - 1) // 2
        flagged_pairs = len(results_df[results_df['similarity_score'] >= threshold])
        
        col1.metric("Total Submissions", total_submissions)
        col2.metric("Total Comparisons", total_comparisons)
        col3.metric("Flagged Pairs", flagged_pairs)
        col4.metric("Detection Rate", f"{(flagged_pairs / max(total_comparisons, 1) * 100):.1f}%")
        
        # Results table
        st.subheader("📊 Suspicious Pairs")
        st.caption("📌 **Note:** Scores are adjusted (perfect matches 1.0 kept, others reduced 22.56%)")
        
        # Filter by threshold
        filtered_df = results_df[results_df['similarity_score'] >= threshold].copy()
        
        if len(filtered_df) > 0:
            # Color-code by severity (using adjusted score)
            def color_severity(val):
                if val >= 0.8:
                    return 'background-color: #ffcccc'  # Red
                elif val >= 0.5:
                    return 'background-color: #ffeecc'  # Orange
                else:
                    return 'background-color: #ffffcc'  # Yellow
            
            # Display top 20 with both raw and adjusted scores
            display_cols = ['student1', 'student2', 'raw_similarity', 'similarity_score']
            display_df = filtered_df[display_cols].head(20).style.applymap(
                color_severity,
                subset=['similarity_score']
            ).format({
                'raw_similarity': '{:.4f}',
                'similarity_score': '{:.4f}'
            })
            
            st.dataframe(display_df, use_container_width=True)
            
            st.dataframe(display_df, use_container_width=True)
            
            if len(filtered_df) > 20:
                st.info(f"Showing top 20 of {len(filtered_df)} flagged pairs. Download full results below.")
        else:
            st.info(f"No pairs found with similarity >= {threshold}")
        
        # Download section
        st.markdown("---")
        col_download1, col_download2 = st.columns(2)
        
        with col_download1:
            # CSV Download
            csv = results_df.to_csv(index=False)
            st.download_button(
                label="� Download Results (CSV)",
                data=csv,
                file_name=f"plagiarism_results_{project_name.replace(' ', '_')}.csv" if project_name else "plagiarism_results.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        with col_download2:
            # PDF Report Generation
            try:
                pdf_path = f"plagiarism_report_{project_name.replace(' ', '_')}.pdf" if project_name else "plagiarism_report.pdf"
                
                # Generate PDF
                generate_pdf_report(
                    results_df=results_df,
                    output_path=pdf_path,
                    project_name=project_name if project_name else "Plagiarism Detection",
                    threshold=threshold,
                    k=k,
                    w=w,
                    total_submissions=total_submissions,
                    total_comparisons=len(results_df)
                )
                
                # Offer download
                with open(pdf_path, "rb") as pdf_file:
                    pdf_bytes = pdf_file.read()
                    st.download_button(
                        label="� Download PDF Report",
                        data=pdf_bytes,
                        file_name=pdf_path,
                        mime="application/pdf",
                        use_container_width=True,
                        type="primary"
                    )
                
                # Clean up
                Path(pdf_path).unlink(missing_ok=True)
                
            except Exception as e:
                st.error(f"Failed to generate PDF: {e}")
        
        # Network Graph Visualization
        st.markdown("---")
        with st.expander("🕸️ Plagiarism Network Graph", expanded=False):
            st.markdown("""
            **Visualize plagiarism relationships as a network:**
            - **Nodes** = Students (size shows involvement level)
            - **Edges** = Plagiarism pairs (thickness shows similarity)
            - **Colors** = Detected clusters/rings
            """)
            
            try:
                # Build graph with current threshold
                graph = build_plagiarism_graph(filtered_df, threshold=threshold)
                
                if len(graph.nodes()) > 0:
                    # Show statistics
                    col_graph1, col_graph2, col_graph3 = st.columns(3)
                    with col_graph1:
                        st.metric("Students Involved", len(graph.nodes()))
                    with col_graph2:
                        st.metric("Connections", len(graph.edges()))
                    with col_graph3:
                        clusters = detect_clusters(graph)
                        significant_clusters = [c for c in clusters if len(c) >= 2]
                        st.metric("Detected Clusters", len(significant_clusters))
                    
                    # Show interactive graph
                    fig = create_interactive_plot(graph, title="Plagiarism Network", threshold=threshold)
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Show cluster details
                    if len(significant_clusters) > 0:
                        st.markdown("### 🎯 Detected Plagiarism Clusters")
                        cluster_df = get_cluster_summary(clusters)
                        st.dataframe(cluster_df, use_container_width=True)
                        
                        # High-risk students
                        st.markdown("### ⚠️ High-Risk Students")
                        high_risk = identify_high_risk_students(graph, top_n=10)
                        
                        risk_data = []
                        for student, connections, avg_sim in high_risk:
                            risk_data.append({
                                'Student': student,
                                'Connections': connections,
                                'Avg Similarity': f"{avg_sim:.4f}",
                                'Risk Level': '🔴 HIGH' if connections >= 3 else '🟡 MODERATE'
                            })
                        
                        risk_df = pd.DataFrame(risk_data)
                        st.dataframe(risk_df, use_container_width=True)
                    else:
                        st.info("No clusters detected. Most plagiarism cases are isolated pairs.")
                else:
                    st.warning("No network to display. Lower the threshold to see connections.")
            
            except Exception as e:
                st.error(f"Failed to generate network graph: {e}")
                st.exception(e)
        
        # Optional heatmap
        with st.expander("📈 Similarity Heatmap (Interactive)", expanded=False):
            if total_submissions <= 60:  # Only show for reasonable sizes
                # Create similarity matrix
                student_ids = list(submissions.keys())
                n = len(student_ids)
                similarity_matrix = [[0.0] * n for _ in range(n)]
                
                # Fill the matrix
                for _, row in results_df.iterrows():
                    i = student_ids.index(row['student1'])
                    j = student_ids.index(row['student2'])
                    similarity_matrix[i][j] = row['similarity_score']
                    similarity_matrix[j][i] = row['similarity_score']
                
                # Diagonal = 1.0
                for i in range(n):
                    similarity_matrix[i][i] = 1.0
                
                # Create heatmap
                fig = go.Figure(data=go.Heatmap(
                    z=similarity_matrix,
                    x=student_ids,
                    y=student_ids,
                    colorscale='RdYlGn_r',
                    text=[[f"{val:.2f}" for val in row] for row in similarity_matrix],
                    texttemplate="%{text}",
                    textfont={"size": 8},
                    hoverongaps=False
                ))
                
                fig.update_layout(
                    title="Pairwise Similarity Matrix",
                    xaxis_title="Student ID",
                    yaxis_title="Student ID",
                    height=max(600, n * 15)
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning(f"Heatmap disabled for {total_submissions} submissions (too large). Showing table only.")
        
        # Download button
        st.subheader("💾 Download Results")
        csv_data = results_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Full Results CSV",
            data=csv_data,
            file_name=f"plagiarism_results_{project_name if project_name else 'output'}.csv",
            mime="text/csv",
            use_container_width=True
        )
        
        # Detailed analysis
        with st.expander("🔬 Detailed Analysis"):
            st.markdown("### Distribution of Similarity Scores")
            
            fig_hist = px.histogram(
                results_df,
                x='similarity_score',
                nbins=20,
                title="Similarity Score Distribution",
                labels={'similarity_score': 'Similarity Score', 'count': 'Frequency'}
            )
            fig_hist.add_vline(x=threshold, line_dash="dash", line_color="red", 
                              annotation_text=f"Threshold={threshold}")
            st.plotly_chart(fig_hist, use_container_width=True)
            
            st.markdown("### Statistics")
            stats_df = results_df['similarity_score'].describe()
            st.dataframe(stats_df, use_container_width=True)
        
        # Code Comparison Viewer (at the end)
        st.markdown("---")
        st.header("👀 Code Comparison Viewer")
        st.markdown("Select any suspicious pair to view their code side-by-side with syntax highlighting")
        
        if len(filtered_df) > 0:
            # Initialize session state for selected pair index
            if 'selected_pair_index' not in st.session_state:
                st.session_state.selected_pair_index = 0
            
            # Create list of pairs for selection - ALL PAIRS, not just top 50
            pair_options = []
            for idx, row in filtered_df.iterrows():
                s1 = row['student1']
                s2 = row['student2']
                score = row['similarity_score']
                pair_options.append(f"{s1} ↔ {s2} (Score: {score:.4f})")
            
            # Selectbox for choosing pair
            selected_pair = st.selectbox(
                f"Select a pair to compare ({len(pair_options)} flagged pairs):",
                options=pair_options,
                index=st.session_state.selected_pair_index,
                key="pair_selector",
                help="Choose any suspicious pair to view their code side-by-side"
            )
            
            # Update session state when selection changes
            st.session_state.selected_pair_index = pair_options.index(selected_pair)
            
            if selected_pair:
                # Parse selected pair
                pair_parts = selected_pair.split(" ↔ ")
                student1_id = pair_parts[0]
                student2_parts = pair_parts[1].split(" (Score: ")
                student2_id = student2_parts[0]
                
                # Load submissions and languages
                submissions, languages = load_submissions_from_csv(temp_csv_path)
                
                # Get code for both students and FIX NEWLINES
                code1 = submissions.get(student1_id, "Code not found")
                code2 = submissions.get(student2_id, "Code not found")
                
                # CRITICAL FIX: Replace escaped newlines with actual newlines
                code1 = code1.replace('\\n', '\n').replace('\\t', '\t')
                code2 = code2.replace('\\n', '\n').replace('\\t', '\t')
                
                lang1 = languages.get(student1_id, "python")
                lang2 = languages.get(student2_id, "python")
                
                # Get similarity score
                similarity_score = filtered_df[
                    (filtered_df['student1'] == student1_id) & 
                    (filtered_df['student2'] == student2_id)
                ]['similarity_score'].values[0]
                
                # Severity badge
                if similarity_score >= 0.8:
                    severity_emoji = "🔴"
                    severity_text = "HIGH RISK"
                elif similarity_score >= 0.5:
                    severity_emoji = "🟡"
                    severity_text = "MODERATE RISK"
                else:
                    severity_emoji = "🟢"
                    severity_text = "LOW RISK"
                
                # Header with comparison info
                st.markdown(f"### {severity_emoji} Comparing: `{student1_id}` vs `{student2_id}`")
                st.markdown(f"**Similarity Score:** `{similarity_score:.4f}` | **Severity:** {severity_text} | **Languages:** {lang1} ↔ {lang2}")
                
                # Display side-by-side
                col_code1, col_code2 = st.columns(2)
                
                with col_code1:
                    st.markdown(f"#### 📄 Student: {student1_id}")
                    st.caption(f"Language: {lang1.upper()}")
                    st.code(code1, language=lang1, line_numbers=True)
                
                with col_code2:
                    st.markdown(f"#### 📄 Student: {student2_id}")
                    st.caption(f"Language: {lang2.upper()}")
                    st.code(code2, language=lang2, line_numbers=True)
        else:
            st.info("No pairs available for comparison. Adjust threshold to see more results.")
    
    
    except Exception as e:
        st.error(f"❌ Detection failed: {e}")
        st.exception(e)
        st.session_state.detection_run = False
        st.session_state.results_df = None
    
    # Note: Don't delete temp file here - keep it for code viewer access
    # It will be cleaned up when user uploads a new file

elif uploaded_file and not st.session_state.detection_run:
    # File uploaded but not run yet
    st.info("📂 CSV file uploaded. Click '🚀 Run Detection' in the sidebar to start.")
    
    # Preview the CSV
    try:
        df_preview = pd.read_csv(uploaded_file)
        st.subheader("Preview of Uploaded Data")
        st.dataframe(df_preview.head(10), use_container_width=True)
        st.caption(f"Total rows: {len(df_preview)}")
    except Exception as e:
        st.error(f"Failed to preview CSV: {e}")

# Footer
st.markdown("---")
st.caption("Built with Streamlit • Powered by Winnowing Algorithm • Version 1.0")
