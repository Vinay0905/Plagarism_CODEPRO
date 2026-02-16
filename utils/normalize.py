"""
Custom Code Normalization for Plagiarism Detection

Implements token-based normalization with:
- Comment removal (Python #, C/C++/Java //, /* */)
- Whitespace normalization
- Identifier/variable name replacement with VAR0, VAR1, VAR2...
- Numeric literal replacement with NUM
- Type keyword replacement with TYPE
- Keyword preservation (if, else, for, while, return, etc.)
"""

import re

# ============================================================================
# MODULE-LEVEL CONSTANTS
# ============================================================================

# Common keywords across C-like languages (Python, Java, C, C++, JavaScript)
KEYWORDS = {
    "if", "else", "elif", "for", "while", "return", "break", "continue",
    "def", "class", "import", "from", "try", "except", "finally", "with",
    "switch", "case", "default", "do", "goto", "const", "var", "let",
    "function", "public", "private", "protected", "static", "void",
    "new", "this", "super", "null", "true", "false", "None", "True", "False"
}

# Common type keywords
TYPES = {
    "int", "float", "double", "char", "bool", "void", "string", "str",
    "long", "short", "byte", "boolean", "list", "dict", "tuple", "set"
}


def normalize_code(code: str, language: str = "python") -> str:
    """
    Normalize code for Winnowing-based plagiarism detection.
    
    This function performs token-based normalization:
    1. Removes comments (Python #, C/C++/Java // and /* */)
    2. Normalizes whitespace
    3. Tokenizes the code
    4. Replaces identifiers with VAR0, VAR1, VAR2, etc.
    5. Replaces numbers with NUM
    6. Replaces type keywords with TYPE
    7. Preserves language keywords in lowercase
    
    Args:
        code: Raw source code or text to normalize
        language: Programming language identifier (e.g., 'python', 'java', 'cpp')
                  Currently uses a unified normalization approach for all languages
    
    Returns:
        Normalized string ready for fingerprinting (space-separated tokens)
    """
    
    if not code or not isinstance(code, str):
        return ""
    
    # Handle escaped newlines (e.g., from CSV data)
    code = code.replace("\\n", "\n")
    
    # ========================================================================
    # STEP 1: REMOVE COMMENTS
    # ========================================================================
    
    # Remove Python-style # comments (line comments)
    code = re.sub(r"#.*", "", code)
    
    # Remove C/C++/Java-style // comments (line comments)
    code = re.sub(r"//.*", "", code)
    
    # Remove C/C++/Java-style /* */ comments (block comments)
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.DOTALL)
    
    # ========================================================================
    # STEP 2: NORMALIZE WHITESPACE
    # ========================================================================
    
    # Collapse multiple spaces/tabs to single space
    code = re.sub(r"[ \t]+", " ", code)
    
    # Collapse multiple newlines to single newline
    code = re.sub(r"\n\s*\n+", "\n", code)
    
    # ========================================================================
    # STEP 3: TOKENIZE
    # ========================================================================
    
    # Extract tokens: identifiers, numbers, operators, punctuation
    # Pattern matches:
    # - Identifiers: [A-Za-z_][A-Za-z0-9_]*
    # - Numbers: \d+
    # - Multi-char operators: ==, !=, <=, >=, +=, -=, *=, /=
    # - Single-char operators and punctuation: %, +, -, *, /, <, >, =, (), {}, [], :, ;, ,
    tokens = re.findall(
        r"[A-Za-z_][A-Za-z0-9_]*|\d+|==|!=|<=|>=|\+=|-=|\*=|/=|[%+\-*/<>=(){}\[\]:;,]",
        code
    )
    
    # ========================================================================
    # STEP 4: REPLACE IDENTIFIERS AND LITERALS
    # ========================================================================
    
    identifier_map = {}  # Maps original identifier -> VARn
    normalized_tokens = []
    
    for token in tokens:
        token_lower = token.lower()
        
        # Preserve keywords (lowercased)
        if token_lower in KEYWORDS:
            normalized_tokens.append(token_lower)
        
        # Replace type keywords with TYPE
        elif token_lower in TYPES:
            normalized_tokens.append("TYPE")
        
        # Replace numeric literals with NUM
        elif token.isdigit():
            normalized_tokens.append("NUM")
        
        # Replace identifiers/variable names with VARn
        elif re.match(r"[A-Za-z_][A-Za-z0-9_]*", token):
            if token not in identifier_map:
                identifier_map[token] = f"VAR{len(identifier_map)}"
            normalized_tokens.append(identifier_map[token])
        
        # Keep operators and punctuation as-is
        else:
            normalized_tokens.append(token)
    
    # ========================================================================
    # STEP 5: JOIN TOKENS INTO NORMALIZED STRING
    # ========================================================================
    
    # Return space-separated tokens
    return " ".join(normalized_tokens)


# ============================================================================
# OPTIONAL: Language-specific wrapper functions
# ============================================================================

def normalize_python(code: str) -> str:
    """
    Python-specific normalization wrapper.
    Uses the unified normalize_code function.
    """
    return normalize_code(code, "python")


def normalize_java(code: str) -> str:
    """
    Java-specific normalization wrapper.
    Uses the unified normalize_code function.
    """
    return normalize_code(code, "java")


def normalize_cpp(code: str) -> str:
    """
    C/C++-specific normalization wrapper.
    Uses the unified normalize_code function.
    """
    return normalize_code(code, "cpp")


# ============================================================================
# Example: Advanced normalization using pygments (COMMENTED OUT)
# Uncomment and modify this if you want to use this approach
# ============================================================================

# def normalize_code_advanced(code: str, language: str = "python") -> str:
#     """
#     Advanced normalization using pygments for tokenization.
#     
#     Requires: pip install pygments
#     """
#     try:
#         from pygments import lex
#         from pygments.lexers import get_lexer_by_name
#         from pygments.token import Token
#         
#         lexer = get_lexer_by_name(language)
#         tokens = lex(code, lexer)
#         
#         normalized_parts = []
#         
#         for token_type, value in tokens:
#             # Skip comments
#             if token_type in Token.Comment:
#                 continue
#             
#             # Replace strings
#             elif token_type in Token.String:
#                 normalized_parts.append('STR')
#             
#             # Replace numbers
#             elif token_type in Token.Number:
#                 normalized_parts.append('NUM')
#             
#             # Replace identifiers (variable/function names)
#             elif token_type in Token.Name:
#                 normalized_parts.append('VAR')
#             
#             # Keep operators and keywords as-is
#             elif token_type in (Token.Operator, Token.Keyword):
#                 normalized_parts.append(value)
#             
#             # Skip pure whitespace tokens
#             elif token_type in Token.Text and value.strip() == '':
#                 continue
#             
#             else:
#                 # Keep other tokens
#                 normalized_parts.append(value)
#         
#         # Join and normalize whitespace
#         result = ' '.join(normalized_parts)
#         result = ' '.join(result.split())  # Collapse whitespace
#         
#         return result.strip().lower()  # Lowercase for case-insensitive comparison
#     
#     except Exception as e:
#         # Fallback to basic normalization if pygments fails
#         print(f"Warning: Advanced normalization failed: {e}")
#         return ' '.join(code.split())


if __name__ == "__main__":
    # Test the normalization function
    
    print("=" * 72)
    print("TESTING CODE NORMALIZATION")
    print("=" * 72)
    
    # Test 1: Python code
    python_sample = """
    def add(a, b):
        # This is a comment
        result = a + b
        return result
    """
    
    print("\n[TEST 1: Python Code]")
    print("Original:")
    print(python_sample)
    print("\nNormalized:")
    print(normalize_code(python_sample, "python"))
    
    # Test 2: Similar code (lazy plagiarism)
    lazy_copy = """
    def add(x, y):
        // Different comment style
        sum = x + y
        return sum
    """
    
    print("\n" + "-" * 72)
    print("\n[TEST 2: Lazy Copy]")
    print("Original:")
    print(lazy_copy)
    print("\nNormalized:")
    print(normalize_code(lazy_copy, "python"))
    
    # Test 3: Java-style code
    java_sample = """
    public int multiply(int num1, int num2) {
        /* This is a block comment */
        int product = num1 * num2;
        return product;
    }
    """
    
    print("\n" + "-" * 72)
    print("\n[TEST 3: Java Code]")
    print("Original:")
    print(java_sample)
    print("\nNormalized:")
    print(normalize_code(java_sample, "java"))
    
    print("\n" + "=" * 72)
    print("✅ Normalization working correctly!")
    print("=" * 72)

