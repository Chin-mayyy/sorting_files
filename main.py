import json
import shutil
from pathlib import Path
from typing import List, Dict, Set
from datetime import datetime

def read_json_files(folder_path: str) -> List[Dict]:
    """
    Read all TXT files containing JSON data from the specified folder.

    Args:
        folder_path (str): Path to the folder containing TXT files with JSON data

    Returns:
        List[Dict]: List of parsed JSON objects
    """
    json_data = []
    folder = Path(folder_path)

    if not folder.exists():
        print(f"Error: Folder '{folder_path}' does not exist.")
        return json_data

    for file_path in folder.glob("*.txt"):
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
                json_data.append(data)
                print(f"Successfully read: {file_path.name}")
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON in {file_path.name}: {e}")
        except Exception as e:
            print(f"Error reading {file_path.name}: {e}")

    return json_data

def extract_template_names(json_data: List[Dict]) -> Set[str]:
    """
    Extract all unique template names from the tasks array in JSON data.

    Args:
        json_data (List[Dict]): List of parsed JSON objects

    Returns:
        Set[str]: Set of unique template names
    """
    template_names = set()

    for data in json_data:
        if 'tasks' in data and isinstance(data['tasks'], list):
            for task in data['tasks']:
                if isinstance(task, dict) and 'templateName' in task:
                    template_names.add(task['templateName'])

    return template_names

def find_matching_files(search_folder: str, template_names: Set[str]) -> Dict[str, List[str]]:
    """
    Search for files matching template names in the given folder and subfolders.
    File names are compared without extensions.

    Args:
        search_folder (str): Path to the folder to search in
        template_names (Set[str]): Set of template names to search for

    Returns:
        Dict[str, List[str]]: Dictionary mapping template names to list of matching file paths
    """
    matches = {template: [] for template in template_names}
    search_path = Path(search_folder)

    if not search_path.exists():
        print(f"Error: Search folder '{search_folder}' does not exist.")
        return matches

    # Walk through all files in the directory tree
    for file_path in search_path.rglob("*"):
        if file_path.is_file():
            # Get filename without extension
            file_stem = file_path.stem

            # Check if this filename matches any template name
            for template_name in template_names:
                if file_stem == template_name:
                    matches[template_name].append(str(file_path))

    return matches

def move_files_and_log_missing(template_names: Set[str], matches: Dict[str, List[str]],
                              destination_folder: str, missing_log_file: str) -> Dict[str, int]:
    """
    Move found files to destination folder and log missing template names to a text file.

    Args:
        template_names (Set[str]): Set of template names found
        matches (Dict[str, List[str]]): Dictionary of matches
        destination_folder (str): Path to folder where found files should be moved
        missing_log_file (str): Path to text file for logging missing templates

    Returns:
        Dict[str, int]: Statistics about moved files and missing templates
    """
    stats = {"moved_files": 0, "missing_templates": 0, "errors": 0}

    # Create destination folder if it doesn't exist
    dest_path = Path(destination_folder)
    try:
        dest_path.mkdir(parents=True, exist_ok=True)
        print(f"Destination folder ready: {destination_folder}")
    except Exception as e:
        print(f"Error creating destination folder: {e}")
        return stats

    moved_files = []
    missing_templates = []

    # Process each template
    for template_name in sorted(template_names):
        if matches[template_name]:
            # Move all matching files
            for file_path in matches[template_name]:
                try:
                    source_path = Path(file_path)
                    dest_file_path = dest_path / source_path.name

                    # Handle filename conflicts by adding a number suffix
                    counter = 1
                    original_dest = dest_file_path
                    while dest_file_path.exists():
                        stem = original_dest.stem
                        suffix = original_dest.suffix
                        dest_file_path = dest_path / f"{stem}_{counter}{suffix}"
                        counter += 1

                    shutil.move(str(source_path), str(dest_file_path))
                    moved_files.append(f"'{template_name}' → {dest_file_path}")
                    stats["moved_files"] += 1
                    print(f"✓ Moved: {source_path.name} → {dest_file_path}")

                except Exception as e:
                    print(f"✗ Error moving {file_path}: {e}")
                    stats["errors"] += 1
        else:
            # Template not found
            missing_templates.append(template_name)
            stats["missing_templates"] += 1

    # Write missing templates to log file
    if missing_templates:
        try:
            with open(missing_log_file, 'w', encoding='utf-8') as log_file:
                log_file.write("Missing Template Files Report\n")
                log_file.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                log_file.write(f"{'='*50}\n\n")
                log_file.write(f"Total missing templates: {len(missing_templates)}\n\n")

                for i, template in enumerate(missing_templates, 1):
                    log_file.write(f"{i}. {template}\n")

            print(f"✓ Missing templates logged to: {missing_log_file}")
        except Exception as e:
            print(f"✗ Error writing missing templates log: {e}")
            stats["errors"] += 1

    return stats

def print_results(template_names: Set[str], matches: Dict[str, List[str]], stats: Dict[str, int]):
    """
    Print the results of the template matching and file operations.

    Args:
        template_names (Set[str]): Set of template names found
        matches (Dict[str, List[str]]): Dictionary of matches
        stats (Dict[str, int]): Statistics about the operations
    """
    print("\n" + "="*60)
    print("TEMPLATE MATCHING AND FILE OPERATION RESULTS")
    print("="*60)

    print(f"\nFound {len(template_names)} unique template names")
    print(f"Files moved: {stats['moved_files']}")
    print(f"Missing templates: {stats['missing_templates']}")
    print(f"Errors encountered: {stats['errors']}")

    if stats['moved_files'] > 0 or stats['missing_templates'] > 0:
        print("\nDetailed results:")

        # Show moved files
        moved_count = 0
        missing_count = 0

        for template_name in sorted(template_names):
            if matches[template_name]:
                moved_count += len(matches[template_name])
                print(f"✓ '{template_name}': {len(matches[template_name])} file(s) moved")
            else:
                missing_count += 1
                print(f"✗ '{template_name}': Not found")

    print("\nOperation completed successfully!")

def main():
    """
    Main function to orchestrate the template matching process.
    """
    print("JSON Template Matcher and File Organizer")
    print("=" * 40)

    # Configuration - Constant folder paths
    JSON_FOLDER = "json_files"  # Folder containing TXT files with JSON data
    SEARCH_FOLDER = "FinalTemplateFolder"  # Folder to search for template files
    DESTINATION_FOLDER = "moved_templates"  # Folder where found files will be moved
    MISSING_LOG_FILE = "missing_templates.txt"  # Log file for missing templates

    print("\nConfiguration:")
    print(f"TXT files folder (with JSON data): {JSON_FOLDER}")
    print(f"Search folder: {SEARCH_FOLDER}")
    print(f"Destination folder: {DESTINATION_FOLDER}")
    print(f"Missing templates log: {MISSING_LOG_FILE}")
    print("-" * 60)

    # Step 1: Read JSON files
    print("\nStep 1: Reading TXT files containing JSON data...")
    json_data = read_json_files(JSON_FOLDER)
    if not json_data:
        print("No TXT files found or all files failed to parse.")
        return

    # Step 2: Extract template names
    print("\nStep 2: Extracting template names...")
    template_names = extract_template_names(json_data)
    if not template_names:
        print("No template names found in the JSON files.")
        return

    print(f"Found {len(template_names)} unique template names")

    # Step 3: Search for matching files
    print("\nStep 3: Searching for matching files...")
    matches = find_matching_files(SEARCH_FOLDER, template_names)

    # Step 4: Move files and log missing ones
    print("\nStep 4: Moving found files and logging missing templates...")
    stats = move_files_and_log_missing(template_names, matches, DESTINATION_FOLDER, MISSING_LOG_FILE)

    # Step 5: Display results
    print_results(template_names, matches, stats)

if __name__ == "__main__":
    main()
