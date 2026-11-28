"""Execute the complete implemented hydraulic verification suite from FloodOpt."""
from pathlib import Path
import subprocess
import sys

def main():
    folder=Path(__file__).resolve().parent
    commands=[
        ["-B","-m","unittest","test_hydraulic_solver","-v"],
        ["-B","convergence_study.py"],
        ["-B","paper_benchmarks.py","--group","all"],
        ["-B","grid_benchmarks.py"],
        ["-B","summarize_benchmarks.py"],
    ]
    for command in commands:
        subprocess.run([sys.executable,*command],cwd=folder,check=True)
    print("Implemented benchmark suite completed. Urban paper replication still requires original inputs.")
    print(folder/"benchmarks"/"HYDRAULIC_IMPLEMENTATION_REPORT.md")

if __name__=="__main__":main()
