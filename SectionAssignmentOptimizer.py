#Noah Larbalestier
#CS 76 25S
#PA4 - Professor Soroush Vosoughi

#This file contains the SectionAssignmentOptimizer module, which is used to find the minimum number of sections to assign students to.

#imports
from itertools import combinations
from math import ceil
from SectionAssignmentCSP import Section, Student, SectionAssignmentCSP
from SectionAssignmentCSP import SectionAssignmentCSP as SA
import csv
import sys
import os

#load sections from the csv
def load_sections_csv(path: str) -> list:
    out: list = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sid = row.get("section_id", "").strip()
            time = row.get("time", "").strip()
            leader = row.get("leader", "").strip()
            cap_str = row.get("capacity", "").strip()
            cap = int(cap_str) if cap_str else 0
            out.append(Section(sid, time, leader, cap))
    return out

#load students from the csv
def load_students_csv(path: str) -> list:
    out: list = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sid = row.get("student_id", "").strip()
            name = row.get("name", "").strip()
            gender = row.get("gender", "").strip() or None
            avail_raw = row.get("availability", "").strip()
            availability = {t.strip() for t in avail_raw.split(";") if t.strip()} if avail_raw else set()
            out.append(Student(sid, name, availability, gender))
    return out

#load pairs from the csv
def load_pairs_csv(path: str | None) -> list:
    if not path or not os.path.exists(path):
        return []
    out: list = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            a = row.get("student_id_a", "").strip()
            b = row.get("student_id_b", "").strip()
            if a and b:
                out.append((a, b))
    return out

#find the minimum number of sections to assign students to
def find_min_sections(students: list, sections: list, cannot_pair: list | None = None):
    #Try increasing sub-sizes of sections; return first feasible assignment and subset
    n_students = len(students)
    #lower bound based on total capacity
    max_capacity_per_subset = [s.capacity for s in sections]
    # start at theoretical lower bound: ceil(n / max_capacity_of_best_subset_size_k) ~ ceil(n / max(capacity)) //math here inspired by AI generated code.
    min_k = ceil(n_students / max(max_capacity_per_subset)) if max_capacity_per_subset else 0
    min_k = max(1, min_k)
    #try increasing sub-sizes of sections
    for k in range(min_k, len(sections) + 1):
        for subset in combinations(sections, k):
            if sum(s.capacity for s in subset) < n_students:
                continue
            #create a new section assignment CSP
            sa = SA(students, list(subset))
            sol = sa.solve(cannot_pair=cannot_pair)
            if sol is not None:
                return sol, list(subset)
    return None, None

#driver - AI generated code via Cursor Agent
if __name__ == "__main__":
    # CLI: python SectionAssignmentOptimizer.py sections.csv students.csv [pairs.csv]
    args = sys.argv[1:]
    if len(args) < 2:
        print("Usage: python SectionAssignmentOptimizer.py sections.csv students.csv [pairs.csv]")
        sys.exit(1)
    sections = load_sections_csv(args[0])
    students = load_students_csv(args[1])
    pairs = load_pairs_csv(args[2]) if len(args) >= 3 else []
    sol, subset = find_min_sections(students, sections, cannot_pair=pairs)
    if sol is None:
        print("No feasible assignment found")
    else:
        print(f"Used {len(subset)} section(s): {[s.section_id for s in subset]}")
        sa = SA(students, subset)
        lines = sa.render(sol)
        for line in lines:
            print(line)


