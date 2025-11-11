#Noah Larbalestier
#CS 76 25F
#PA4 - Professor Soroush Vosoughi

#This file contains the SectionAssignmentCSP class module, which is the CSP class for the section assignment problem. it converts the section assignment problem to a CSP and 
# implements the solve method to solve the section assignment problem.

#imports
from collections import defaultdict
import csv
import sys
import os
from ConstraintSatisfactionProblem import ConstraintSatisfactionProblem
from Constraint import NotEqualConstraint, AtMostCapacityConstraint
from MinConflicts import MinConflictsSolver

#section class -- a section has an id, time, leader, and capacity
class Section:
    def __init__(self, section_id: str, time: str, leader: str, capacity: int):
        self.section_id = section_id
        self.time = time
        self.leader = leader
        self.capacity = capacity

#student class -- a student has an id, name, availability, and gender
class Student:
    def __init__(self, student_id: str, name: str, availability: set, gender: str | None = None):
        self.student_id = student_id
        self.name = name
        self.availability = availability  # set of time strings
        self.gender = gender

#section assignment csp class takes a list of studentds and a list of sections
class SectionAssignmentCSP:
    def __init__(self, students: list, sections: list):
        self.students = students
        self.sections = sections

    #convert the section assignment problem to a CSP
    def to_csp(self, cannot_pair: list | None = None):
        #Vars- each student is a variable assigned to a section_id
        variables = set(s.student_id for s in self.students)

        #Domains- sections whose time is in the student's availability
        domains = defaultdict(set)
        time_by_section = {sec.section_id: sec.time for sec in self.sections}
        for s in self.students:
            for sec in self.sections:
                if sec.time in s.availability:
                    domains[s.student_id].add(sec.section_id)
        constraints = []

        #Binary Cs. specific student pairs cannot be in the same section
        # cannot_pair is list of tuples of student_id pairs
        if cannot_pair:
            for a, b in cannot_pair:
                constraints.append(NotEqualConstraint(a, b))

        #capacity constraints: for each section, at most capacity N students assigned to that section //N- ary
        scope = tuple(s.student_id for s in self.students)
        for sec in self.sections:
            constraints.append(AtMostCapacityConstraint(scope, sec.section_id, sec.capacity))

        return ConstraintSatisfactionProblem(variables, domains, constraints)

    def solve(self, cannot_pair: list | None = None):
        #checks

        # 1-total capacity covers all students
        total_capacity = sum(sec.capacity for sec in self.sections)
        if total_capacity < len(self.students):
            return None

        # 2-each student have at least one available section time
        times = {s.time for s in self.sections}
        for stu in self.students:
            if not (stu.availability & times):
                return None

        # 3-single-section demand- students who ONLY can attend t
        #    must not exceed total capacity at t
        cap_by_time = defaultdict(int)
        for sec in self.sections:
            cap_by_time[sec.time] += sec.capacity
        demand_single = defaultdict(int)

        # students can only attend one sec at a time
        for stu in self.students:
            av = stu.availability & times
            if len(av) == 1:
                t = next(iter(av))
                demand_single[t] += 1
        
        #musnt exceed total capacity at time
        for t, d in demand_single.items():
            if d > cap_by_time.get(t, 0):
                return None
        #cannot_pair is the list of tuples of student_id pairs that cannot be in the same section
        csp = self.to_csp(cannot_pair=cannot_pair)
        return csp.solve()

    #solve the problem using min conflicts - idea for this from Cursor Agent
    def solve_min_conflicts(self, cannot_pair: list | None = None, max_steps: int = 10000, p_random: float = 0.05, greedy_init: bool = True):
        csp = self.to_csp(cannot_pair=cannot_pair)
        mc = MinConflictsSolver(csp)
        return mc.solve(max_steps=max_steps, p_random=p_random, greedy_init=greedy_init)

    #render the assignment as a list of text grouping students by section and time
    def render(self, assignment: dict) -> list:
        # Returns lines of text grouping students by section and time
        students_by_id = {s.student_id: s for s in self.students}
        sections_by_id = {sec.section_id: sec for sec in self.sections}
        grouped = defaultdict(list)
        for sid, sec_id in assignment.items():
            grouped[sec_id].append(sid)

    #group students by section and time
        lines = []
        for sec in self.sections:
            lines.append(f"Section {sec.section_id} (time={sec.time}, leader={sec.leader}, cap={sec.capacity})")
            assigned = grouped.get(sec.section_id, [])
            if not assigned:
                lines.append("  - (empty)")
            else:
                for sid in assigned:
                    s = students_by_id[sid]
                    lines.append(f"  - {s.name} [{s.student_id}]")
        return lines

    #verify the assignment is valid - idea for this from Cursor Agent, basically it jsut checks if the assignment is valid and returns a list of issues if they occur
    def verify(self, assignment: dict, cannot_pair: list | None = None) -> tuple:
        #returns (is_valid: bool, issues: list[str])
        issues = []
        section_ids = {sec.section_id for sec in self.sections}
        time_by_section = {sec.section_id: sec.time for sec in self.sections}
        cap_by_section = {sec.section_id: sec.capacity for sec in self.sections}
        students_by_id = {s.student_id: s for s in self.students}

        #1-ea student assigned to a valid section
        for s in self.students:
            if s.student_id not in assignment:
                issues.append(f"Unassigned student: {s.student_id}")
                continue
            sec_id = assignment[s.student_id]
            if sec_id not in section_ids:
                issues.append(f"Student {s.student_id} assigned to unknown section {sec_id}")
                continue
            # 2- avalibility met
            sec_time = time_by_section[sec_id]
            if sec_time not in s.availability:
                issues.append(f"Student {s.student_id} not available at {sec_time}")

        # 3-section caps respected 
        count = defaultdict(int)
        for sid, sec_id in assignment.items():
            if sec_id in cap_by_section:
                count[sec_id] += 1
        for sec_id, c in count.items():
            if c > cap_by_section[sec_id]:
                issues.append(f"Section {sec_id} over capacity: {c} > {cap_by_section[sec_id]}")

        # 4-cannot-pair obeyed
        if cannot_pair:
            for a, b in cannot_pair:
                if a in assignment and b in assignment and assignment[a] == assignment[b]:
                    issues.append(f"Cannot-pair violated: {a} and {b} both in {assignment[a]}")

        return (len(issues) == 0, issues)

#driver - AI generated code via Cursor Agent, also used agent to learn more about csv usage, loading/parsing csvs
if __name__ == "__main__":
    # CSV CLI usage:
    #   python SectionAssignmentCSP.py sections.csv students.csv [pairs.csv]
    # CSV formats:
    #   sections.csv: section_id,time,leader,capacity
    #   students.csv: student_id,name,gender,availability
    #                 availability is a semicolon-separated list of time strings
    #   pairs.csv (optional): student_id_a,student_id_b  (each row means A and B cannot be in the same section)

    def load_sections_csv(path: str) -> list:
        sections: list = []
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sid = row.get("section_id", "").strip()
                time = row.get("time", "").strip()
                leader = row.get("leader", "").strip()
                cap_str = row.get("capacity", "").strip()
                cap = int(cap_str) if cap_str else 0
                sections.append(Section(sid, time, leader, cap))
        return sections

    def load_students_csv(path: str) -> list:
        students: list = []
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sid = row.get("student_id", "").strip()
                name = row.get("name", "").strip()
                gender = row.get("gender", "").strip() or None
                avail_raw = row.get("availability", "").strip()
                if avail_raw:
                    availability = {t.strip() for t in avail_raw.split(";") if t.strip()}
                else:
                    availability = set()
                students.append(Student(sid, name, availability, gender))
        return students

    def load_pairs_csv(path: str) -> list:
        pairs: list = []
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            # Expect headers: student_id_a,student_id_b
            for row in reader:
                a = row.get("student_id_a", "").strip()
                b = row.get("student_id_b", "").strip()
                if a and b:
                    pairs.append((a, b))
        return pairs

    args = sys.argv[1:]
    if len(args) >= 2 and os.path.exists(args[0]) and os.path.exists(args[1]):
        sections_path = args[0]
        students_path = args[1]
        pairs_path = args[2] if len(args) >= 3 and os.path.exists(args[2]) else None

        sections = load_sections_csv(sections_path)
        students = load_students_csv(students_path)
        cannot_pair = load_pairs_csv(pairs_path) if pairs_path else []

        sa = SectionAssignmentCSP(students, sections)
        sol = sa.solve(cannot_pair=cannot_pair)
        if sol is None:
            print("No assignment found")
        else:
            ok, problems = sa.verify(sol, cannot_pair=cannot_pair)
            print(f"Valid assignment: {ok}")
            if not ok:
                for p in problems:
                    print(" -", p)
            for line in sa.render(sol):
                print(line)
    else:
        # Fallback to small built-in demo if CSVs not provided
        sections = load_sections_csv("/Users/alarbalestier/Desktop/COSC76/PA4/sections.csv")
        students = load_students_csv("/Users/alarbalestier/Desktop/COSC76/PA4/students_100.csv")
        cannot_pair = [("u001", "u002")]  # sample incompatible pair from sample CSV
        sa = SectionAssignmentCSP(students, sections)
        sol = sa.solve(cannot_pair=cannot_pair)
        if sol is None:
            print("No assignment found")
        else:
            for line in sa.render(sol):
                print(line)


