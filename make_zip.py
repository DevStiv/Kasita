import os, zipfile
def create_project_zip(zip_filename="Kasita.zip"):
    exclude_dirs = {'__pycache__', '.git', '.venv', 'venv', 'env', 'tmp', 'temp', 'node_modules'}
    exclude_files = {'.env', zip_filename}; exclude_exts = {'.pyc', '.pyo', '.pyd', '.zip', '.log'}
    current_dir = os.path.abspath(os.path.dirname(__file__))
    zip_path = os.path.join(current_dir, zip_filename)
    total_files = 0
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(current_dir):
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            for file in files:
                if file in exclude_files or os.path.splitext(file)[1].lower() in exclude_exts: continue
                file_path = os.path.join(root, file)
                zipf.write(file_path, os.path.relpath(file_path, current_dir))
                total_files += 1
    print(f"Total files: {total_files}")
if __name__ == "__main__": create_project_zip()
