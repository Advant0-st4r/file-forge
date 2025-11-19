import streamlit as st
from pathlib import Path
from PyPDF2 import PdfMerger
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
import os
import tempfile
import sys

print('sys')
print(sys.executable)
print('path \n \n')
# -------------------------
# Utility Functions
# -------------------------

def list_files(base_path):
    """ Recursively list all files with relative paths """
    base_path = Path(base_path)
    return [f for f in base_path.rglob('*') if f.is_file()]

def create_tree(file_paths, base_path):
    """ Generate a folder tree string """
    tree = {}
    for file_path in file_paths:
        parts = file_path.relative_to(base_path).parts
        current = tree
        for part in parts:
            current = current.setdefault(part, {})
    return tree

def render_tree(tree, prefix=""):
    """ Render the folder tree as a string """
    lines = []
    for i, key in enumerate(tree):
        connector = "|-- " if prefix else ""
        lines.append(f"{prefix}{connector}{key}")
        if tree[key]:
            sub_prefix = prefix + ("|   " if prefix else "    ")
            lines += render_tree(tree[key], sub_prefix)
    return lines

def create_pdf_from_files(file_paths, output_pdf):
    """ Generate a single PDF from a list of files """
    c = canvas.Canvas(output_pdf, pagesize=letter)
    width, height = letter
    text_margin = inch

    for file_path in file_paths:
        # Draw filename as header
        c.setFont("Helvetica-Bold", 14)
        header_text = f"# -------- {file_path.name} -------- #"
        c.drawString(text_margin, height - text_margin, header_text)

        # Read content
        c.setFont("Courier", 10)
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            content = f"Could not read file: {e}"

        # Draw content line by line
        y = height - text_margin*1.5
        for line in content.splitlines():
            if y < text_margin:
                c.showPage()
                y = height - text_margin
            c.drawString(text_margin, y, line)
            y -= 12  # line spacing

        c.showPage()  # start a new page for next file

    c.save()

# -------------------------
# Streamlit App
# -------------------------

st.title("📄 Multi-file to PDF + Folder Tree Tool")
st.markdown("""
Upload multiple files or select a folder. The app will:
- Generate a tree map of your files
- Convert all files into a single PDF
- Include filename headers for each file
- Fully local processing
""")

# File uploader
uploaded_files = st.file_uploader("Upload files or zip folder", accept_multiple_files=True)

# Directory selector for local folder
folder_path = st.text_input("Or enter a folder path:")

if st.button("Process Files"):
    file_paths = []

    if folder_path:
        folder = Path(folder_path)
        if not folder.exists():
            st.error("Folder does not exist!")
        else:
            file_paths = list_files(folder)
            base_path = folder
    elif uploaded_files:
        # Save uploaded files temporarily
        temp_dir = tempfile.TemporaryDirectory()
        for f in uploaded_files:
            path = Path(temp_dir.name) / f.name
            with open(path, 'wb') as out_file:
                out_file.write(f.read())
            file_paths.append(path)
        base_path = Path(temp_dir.name)
    else:
        st.warning("Please provide files or a folder path.")
        st.stop()

    if not file_paths:
        st.warning("No files found!")
        st.stop()

    # -------------------------
    # Display folder tree
    # -------------------------
    tree = create_tree(file_paths, base_path)
    tree_lines = render_tree(tree)
    st.subheader("📁 Folder Structure")
    st.text("\n".join(tree_lines))

    # -------------------------
    # Generate PDF
    # -------------------------
    st.subheader("📄 Generating PDF...")
    output_pdf_path = Path(tempfile.gettempdir()) / "merged_output.pdf"
    create_pdf_from_files(file_paths, str(output_pdf_path))
    st.success(f"PDF created: {output_pdf_path}")

    with open(output_pdf_path, "rb") as f:
        st.download_button(
            label="⬇️ Download PDF",
            data=f,
            file_name="merged_output.pdf",
            mime="application/pdf"
        )
