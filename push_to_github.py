"""Creates the GitHub repo Local-Lab-project and pushes this folder to it.
Needs Git and GitHub CLI (https://cli.github.com). Run: python push_to_github.py"""
import os, shutil, subprocess, sys

REPO = "Local-Lab-project"
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def run(*cmd):
    print(">", " ".join(cmd))
    subprocess.run(cmd, check=True)

def ok(*cmd):
    return subprocess.run(cmd, capture_output=True).returncode == 0

for tool in ("git", "gh"):
    if not shutil.which(tool):
        sys.exit(f"'{tool}' is not installed. Install it, reopen the terminal and run again.")
try:
    if not ok("gh", "auth", "status"):
        run("gh", "auth", "login", "--web", "--git-protocol", "https")
    run("gh", "auth", "setup-git")
    if not os.path.isdir(".git"):
        run("git", "init")
    if not ok("git", "config", "user.name"):
        run("git", "config", "user.name", input("Your name: "))
    if not ok("git", "config", "user.email"):
        run("git", "config", "user.email", input("Your GitHub email: "))
    run("git", "add", ".")
    if not ok("git", "diff", "--cached", "--quiet"):
        run("git", "commit", "-m", "Update LabShare project")
    run("git", "branch", "-M", "main")
    if ok("git", "remote", "get-url", "origin"):
        run("git", "push", "-u", "origin", "main")
    else:  # change --public to --private if you prefer
        run("gh", "repo", "create", REPO, "--public", "--source=.", "--remote=origin", "--push")
    print("Done! Your code is on GitHub.")
except subprocess.CalledProcessError:
    sys.exit("A step failed. Read the message above, fix it and run again.")
