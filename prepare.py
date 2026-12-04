import sys
import shutil
import subprocess
import os
from utils import CONFIG_PATH, CONFIG_TEMPLATE_PATH, DATA_PATH, generate_data

def main():
    print("\nChecking if uv is installed")
    if shutil.which("uv") is None:
        print("uv is not installed on the system. Please install it (https://docs.astral.sh/uv/getting-started/installation/) and try again.")
        sys.exit(1)
    else: print("uv is installed on the system. Continuing")

    print("\nSynchronizing the repository")
    try:
        subprocess.run(["uv", "sync"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error occurred while synchronizing the repository: {e}")
        sys.exit(1)
    print("\nRepository synchronized successfully")

    print("\nCreating configuration file")
    if not os.path.isfile(CONFIG_PATH):
        shutil.copy2(CONFIG_TEMPLATE_PATH, CONFIG_PATH)
        print("Config file created")
    else: print("Config file is present, please check if it's up to date with template config file")

    if not os.path.exists(DATA_PATH):
        print("\nGenerating data")
        generate_data()
    else: print("\nData already generated")

if __name__ == "__main__":
    main()