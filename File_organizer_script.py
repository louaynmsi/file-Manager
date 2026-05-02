import os          # lets us work with files and folders
import shutil      # lets us move files and check disk space
import datetime    # lets us read and format dates and times
import json        # lets us save and read the move log file
import argparse    # lets us read instructions from the terminal
import csv         # lets us export a CSV report file
import time        # lets us pause the script and run loops
from watchdog.observers import Observer              # watches the folder for changes
from watchdog.events import FileSystemEventHandler  # defines what to do when a change happens

# the folder we want to organize
directory = os.path.join(os.path.expanduser("~"), "Downloads")

# lookup table — maps each file extension to its destination folder
extensions = {
    ".pdf": "Documents Files",   # PDF files go to Documents Files
    ".docx": "Documents Files",  # Word files go to Documents Files
    ".xlsx": "Documents Files",  # Excel files go to Documents Files
    ".pptx": "Documents Files",  # PowerPoint files go to Documents Files
    ".csv": "Documents Files",   # CSV files go to Documents Files
    ".txt": "Text Files",        # text files go to Text Files
    ".png": "Image Files",       # PNG images go to Image Files
    ".jpg": "Image Files",       # JPG images go to Image Files
    ".jpeg": "Image Files",      # JPEG images go to Image Files
    ".m4a": "Audio Files",       # M4A audio goes to Audio Files
    ".mp3": "Audio Files",       # MP3 audio goes to Audio Files
    ".mp4": "Video Files"        # MP4 videos go to Video Files
}

# ===================== CLI ARGUMENTS =====================

# create the argument parser — this is the robot's ear
parser = argparse.ArgumentParser(description="File Organizer")

# --dry-run flag: if typed, args.dry_run becomes True — no files will be moved
parser.add_argument("--dry-run", action="store_true", help="Show what would happen without moving files")

# --sort-by flag: lets user pick how to sort files before organizing, defaults to name
parser.add_argument("--sort-by", choices=["name", "date", "size", "last_added"], default="name", help="Sort files before organizing")

# --undo flag: if typed, reverses the last organize run using the log
parser.add_argument("--undo", action="store_true", help="Undo the last organize operation")

# --watch flag: if typed, keeps the script running and watches for new files
parser.add_argument("--watch", action="store_true", help="Watch the folder in real time and auto-organize")

# --report flag: lets user choose to export html or csv report after organizing
parser.add_argument("--report", choices=["html", "csv"], help="Export a report after organizing")

# read everything the user typed in the terminal and store it in args
args = parser.parse_args()

# ===================== FORMAT SIZE =====================

def format_size(size):
    # converts a raw byte number into a human readable string
    if size < 1024:
        return f"{size} B"           # less than 1 KB — show in bytes
    elif size < 1024 ** 2:
        return f"{size / 1024:.1f} KB"       # less than 1 MB — show in KB
    elif size < 1024 ** 3:
        return f"{size / 1024 ** 2:.1f} MB"  # less than 1 GB — show in MB
    else:
        return f"{size / 1024 ** 3:.1f} GB"  # 1 GB or more — show in GB

# ===================== METADATA =====================

def get_metadata(file_path):
    # reads and prints size, modified date, and created date of a file
    size = os.path.getsize(file_path)       # get file size in bytes
    modified = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))  # last modified date
    created = datetime.datetime.fromtimestamp(os.path.getctime(file_path))   # creation date

    print(f"   Size     : {format_size(size)}")                        # print readable size
    print(f"   Modified : {modified.strftime('%Y-%m-%d %H:%M')}")      # print formatted modified date
    print(f"   Created  : {created.strftime('%Y-%m-%d %H:%M')}")       # print formatted created date

# ===================== FOLDER SIZE =====================

def get_folder_size(folder_path):
    # adds up the size of every file inside a folder and returns the total in bytes
    total = 0                                       # start counter at zero
    for f in os.listdir(folder_path):              # loop through every item in the folder
        fp = os.path.join(folder_path, f)          # build the full path of each item
        if os.path.isfile(fp):                     # skip subfolders, only count files
            total += os.path.getsize(fp)           # add file size to the total
    return total                                   # return the final total

# ===================== STORAGE REPORT =====================

def print_storage_report():
    # prints a full breakdown of disk usage and folder sizes
    print("\n========================================")
    print("         STORAGE REPORT")
    print("========================================")

    disk = shutil.disk_usage(directory)            # get total, used, and free disk space
    print(f"Disk Total  : {format_size(disk.total)}")   # print total disk size
    print(f"Disk Used   : {format_size(disk.used)}")    # print used disk space
    print(f"Disk Free   : {format_size(disk.free)}")    # print free disk space
    print("----------------------------------------")

    category_sizes = {}                            # empty dict to store size per category
    for folder_name in set(extensions.values()):  # loop through unique folder names only
        folder_path = os.path.join(directory, folder_name)   # build full folder path
        if os.path.exists(folder_path):           # only calculate if folder actually exists
            size = get_folder_size(folder_path)   # get total size of this category folder
            category_sizes[folder_name] = size    # store it in the dict

    print("Category Breakdown:")
    for folder_name, size in sorted(category_sizes.items()):  # loop through categories alphabetically
        pct = (size / disk.total) * 100           # calculate percentage of total disk
        bar = int(pct * 2)                        # convert percentage to number of # characters
        bar_str = "[" + "#" * bar + "-" * (20 - bar) + "]"   # build the ASCII progress bar
        print(f"  {folder_name:<20} {format_size(size):<10} {bar_str} {pct:.2f}% of disk")  # print the row

    total_managed = sum(category_sizes.values())  # add up all category sizes
    print("----------------------------------------")
    print(f"Total managed size  : {format_size(total_managed)}")  # print total size managed
    print(f"Free space          : {format_size(disk.free)}")       # print free space again

    if disk.free < 5 * 1024 ** 3:                # check if free space is below 5 GB
        print("WARNING: Less than 5 GB free!")   # warn the user if disk is getting full

    print("========================================\n")

# ===================== SORT FILES =====================

def get_files_sorted(directory, sort_by):
    # returns a list of filenames sorted by the chosen method
    files = [f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]
    # list comprehension — get all items in directory but keep only files, not folders

    if sort_by == "name":
        files.sort(key=lambda f: f.lower())      # sort A to Z, case insensitive
    elif sort_by == "size":
        files.sort(key=lambda f: os.path.getsize(os.path.join(directory, f)), reverse=True)
        # sort by file size, biggest first
    elif sort_by == "date":
        files.sort(key=lambda f: os.path.getctime(os.path.join(directory, f)))
        # sort by creation date, oldest first
    elif sort_by == "last_added":
        files.sort(key=lambda f: os.path.getmtime(os.path.join(directory, f)), reverse=True)
        # sort by last modified date, newest first

    return files   # return the sorted list

# ===================== MOVE LOG =====================

# full path where the log file will be saved
log_path = os.path.join(directory, "organizer_log.json")

def load_log():
    # reads the existing log file and returns it as a list
    if os.path.exists(log_path):               # check if log file exists
        with open(log_path, "r") as f:         # open it in read mode
            return json.load(f)                # parse and return the JSON content
    return []                                  # if no log exists yet, return empty list

def save_log(log):
    # saves the log list to the JSON file
    with open(log_path, "w") as f:             # open file in write mode (overwrites)
        json.dump(log, f, indent=4)            # write the list as formatted JSON

# ===================== UNDO =====================

def undo_last_run():
    # reads the log and moves every file back to where it came from
    log = load_log()                           # load the move history

    if not log:                                # if log is empty, nothing to undo
        print("Nothing to undo — log is empty.")
        return

    print(f"\nUndoing {len(log)} moves...\n")  # tell user how many moves will be reversed

    for entry in reversed(log):               # loop through log in reverse order
        src = entry["moved_to"]               # where the file currently is
        dst = os.path.join(directory, entry["filename"])  # where it originally was

        if os.path.exists(src):               # check the file still exists
            shutil.move(src, dst)             # move it back to original location
            print(f"Restored: {entry['filename']} ← {entry['moved_to']}")
        else:
            print(f"Could not restore {entry['filename']} — file not found.")

    save_log([])                              # clear the log after undo is complete
    print("\nUndo complete. Log cleared.")

# ===================== EXPORT HTML REPORT =====================

def export_html(report_data):
    # creates a nicely formatted HTML file showing everything that was moved
    report_path = os.path.join(directory, "organizer_report.html")  # where to save the report
    rows = ""                                  # start with empty rows string
    for entry in report_data:                 # loop through every moved file
        rows += f"""
        <tr>
            <td>{entry['filename']}</td>       
            <td>{entry['category']}</td>       
            <td>{entry['size']}</td>           
            <td>{entry['timestamp']}</td>      
        </tr>"""                              # add one table row per file

    # build the full HTML page as a string
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Organizer Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; padding: 30px; background: #f5f5f5; }}
        h1 {{ color: #333; }}
        table {{ width: 100%; border-collapse: collapse; background: white; }}
        th {{ background: #4CAF50; color: white; padding: 10px; text-align: left; }}
        td {{ padding: 10px; border-bottom: 1px solid #ddd; }}
        tr:hover {{ background: #f0f0f0; }}
    </style>
</head>
<body>
    <h1>📁 File Organizer Report</h1>
    <p>Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    <table>
        <tr>
            <th>Filename</th>
            <th>Category</th>
            <th>Size</th>
            <th>Timestamp</th>
        </tr>
        {rows}
    </table>
</body>
</html>"""

    with open(report_path, "w") as f:         # open report file in write mode
        f.write(html)                         # write the HTML string to the file
    print(f"\nHTML report saved to: {report_path}")

# ===================== EXPORT CSV REPORT =====================

def export_csv(report_data):
    # creates a CSV file showing everything that was moved
    report_path = os.path.join(directory, "organizer_report.csv")   # where to save the report
    with open(report_path, "w", newline="") as f:                    # open in write mode
        writer = csv.DictWriter(f, fieldnames=["filename", "category", "size", "timestamp"])
        # DictWriter lets us write dictionaries as rows using the field names as headers
        writer.writeheader()                  # write the column headers on the first row
        writer.writerows(report_data)         # write all the data rows at once
    print(f"\nCSV report saved to: {report_path}")

# ===================== CORE ORGANIZE FUNCTION =====================

def organize_file(filename, dry_run=False):
    # the main logic — takes one filename and moves it to the right folder
    file_path = os.path.join(directory, filename)   # build the full path of the file

    if not os.path.isfile(file_path):               # skip if it's not a real file
        return None

    # skip our own generated files so they don't get organized
    if filename in ["organizer_log.json", "organizer_report.html", "organizer_report.csv"]:
        return None

    extension_type = os.path.splitext(filename)[1].lower()  # get the extension in lowercase

    if extension_type not in extensions:            # if extension not in our lookup table
        print(f"Could not move {filename}. Unknown file type.")
        return None                                 # skip the file

    folder_name = extensions[extension_type]        # look up the destination folder name
    folder_path = os.path.join(directory, folder_name)       # build the full folder path
    destination_path = os.path.join(folder_path, filename)   # build the full destination path

    final_filename = filename                       # start with the original filename
    if os.path.exists(destination_path):            # check if a file with this name already exists
        name, ext = os.path.splitext(filename)      # split name and extension
        counter = 1                                 # start rename counter at 1
        while os.path.exists(destination_path):     # keep trying until name is free
            final_filename = f"{name}({counter}){ext}"           # try photo(1).jpg, photo(2).jpg...
            destination_path = os.path.join(folder_path, final_filename)  # update destination
            counter += 1                            # increment counter
        print(f"Duplicate found — renamed to {final_filename}")

    if dry_run:                                     # if dry run mode is on
        print(f"[DRY RUN] Would move: {filename} → {folder_name}/{final_filename}")
        return None                                 # don't actually move anything

    os.makedirs(folder_path, exist_ok=True)         # create the folder if it doesn't exist yet
    shutil.move(file_path, destination_path)        # actually move the file
    print(f"Moved {filename} to {folder_name}")
    get_metadata(destination_path)                  # print the file's metadata

    size = format_size(os.path.getsize(destination_path))          # get readable file size
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # get current time

    log = load_log()                               # load existing log
    log.append({                                   # add a new entry to the log
        "filename": filename,                      # original filename
        "moved_to": destination_path,              # where it was moved
        "timestamp": timestamp                     # when it was moved
    })
    save_log(log)                                  # save the updated log immediately

    return {                                       # return entry data for the report
        "filename": filename,
        "category": folder_name,
        "size": size,
        "timestamp": timestamp
    }

# ===================== WATCHDOG HANDLER =====================

class FolderHandler(FileSystemEventHandler):
    # this class defines what happens when a new file appears in the folder
    def on_created(self, event):
        if not event.is_directory:                 # only react to files, not new folders
            filename = os.path.basename(event.src_path)   # get just the filename from full path
            print(f"\nNew file detected: {filename}")
            time.sleep(1)                          # wait 1 second for file to finish downloading
            organize_file(filename)                # organize the new file automatically

# ===================== MAIN =====================

if args.undo:
    # user typed --undo — reverse the last organize run
    undo_last_run()

elif args.watch:
    # user typed --watch — keep script alive and react to new files
    print(f"\nWatching {directory} for new files... (press Ctrl+C to stop)\n")
    event_handler = FolderHandler()               # create the event handler
    observer = Observer()                         # create the folder observer
    observer.schedule(event_handler, directory, recursive=False)  # tell it which folder to watch
    observer.start()                              # start watching
    try:
        while True:                               # keep the script running forever
            time.sleep(1)                         # check every second
    except KeyboardInterrupt:                     # user pressed Ctrl+C
        observer.stop()                           # stop the observer
        print("\nStopped watching.")
    observer.join()                               # wait for observer to fully stop

else:
    # normal run — organize the folder once
    if args.dry_run:
        print("\n*** DRY RUN MODE — no files will be moved ***\n")

    moved = 0                                     # counter for moved files
    skipped = 0                                   # counter for skipped files
    report_data = []                              # list to collect data for the report

    files = get_files_sorted(directory, args.sort_by)  # get sorted file list

    for filename in files:                        # loop through every file
        result = organize_file(filename, dry_run=args.dry_run)  # try to organize it
        if result:                                # if file was successfully moved
            report_data.append(result)            # add to report data
            moved += 1                            # increment moved counter
        elif not args.dry_run:                    # if not moved and not a dry run
            skipped += 1                          # increment skipped counter

    print(f"\nDone! Moved {moved} files, skipped {skipped}.")  # print final summary

    if not args.dry_run:                          # only show report on real runs
        print_storage_report()                    # print the storage breakdown

        if args.report == "html":                 # if user asked for html report
            export_html(report_data)              # generate and save html file
        elif args.report == "csv":                # if user asked for csv report
            export_csv(report_data)               # generate and save csv file