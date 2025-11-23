import os

# Set your target directory here
MAIN_PATH = r"backend"   # <-- put your directory path here (absolute or relative)

IGNORE_FOLDERS = {".git"}
IGNORE_EXTENSIONS = {".html", ".css", ".js"}

def write_directory_contents(root_dir):
    output_file = os.path.join(root_dir, "curr_dir.txt")

    with open(output_file, "w", encoding="utf-8") as out:
        out.write("=== File Contents ===\n\n")

        # Step 1: Write all files and their content
        for folder, subdirs, files in os.walk(root_dir):

            # Remove ignored folders from traversal
            subdirs[:] = [d for d in subdirs if d not in IGNORE_FOLDERS]

            for file in files:
                if file == "curr_dir.txt":
                    continue  # Skip the output file itself

                # Skip by extension
                _, ext = os.path.splitext(file)
                if ext.lower() in IGNORE_EXTENSIONS:
                    continue

                file_path = os.path.join(folder, file)
                rel_path = os.path.relpath(file_path, root_dir)
                out.write(f'{rel_path}="')

                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception as e:
                    content = f"[Error reading file: {e}]"

                # Escape any double quotes
                content = content.replace('"', '\\"')
                out.write(content + '"\n\n')

        # Step 2: Write directory tree structure
        out.write("\n=== Directory Tree ===\n\n")

        for folder, subdirs, files in os.walk(root_dir):

            # Remove ignored folders from tree output too
            subdirs[:] = [d for d in subdirs if d not in IGNORE_FOLDERS]

            level = folder.replace(root_dir, '').count(os.sep)
            indent = ' ' * 4 * level
            out.write(f"{indent}{os.path.basename(folder) or root_dir}\n")
            sub_indent = ' ' * 4 * (level + 1)

            for file in files:
                if file == "curr_dir.txt":
                    continue

                _, ext = os.path.splitext(file)
                if ext.lower() in IGNORE_EXTENSIONS:
                    continue

                out.write(f"{sub_indent}{file}\n")

    print(f"✅ Directory summary saved to: {output_file}")


if __name__ == "__main__":
    if not MAIN_PATH:
        print("❌ Please set MAIN_PATH variable to a valid directory path.")
    else:
        write_directory_contents(MAIN_PATH)
