import sys
import shutil
import subprocess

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

if __name__ == "__main__":
    main()