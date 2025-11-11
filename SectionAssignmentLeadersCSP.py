#Noah Larbalestier
#CS 76 25F
#PA4 - Professor Soroush Vosoughi

#This file contains a CSP model where leaders (TAs) are variables choosing times,
# students are variables choosing times, with constraints:
# - leaders are all diff (exactly one leader per chosen time)
# - students may only choose a time if a leader also chooses that time
# - per time section sizes stay within [n/k - 1, n/k + 1] - idea for this constraint from Cursor Agent, basiclaly it ensures that the section size is not too small or too large
#     n is the number of students, k is the number of leaders 


#imports
from collections import defaultdict
from ConstraintSatisfactionProblem import ConstraintSatisfactionProblem
from Constraint import NotEqualConstraint, StudentRequiresLeaderConstraint, SectionSizeBoundsConstraint

class Leader:
    def __init__(self, leader_id: str, name: str, availability: set):
        self.leader_id = leader_id
        self.name = name
        self.availability = availability  # set of time strings

class StudentSimple:
    def __init__(self, student_id: str, name: str, availability: set):
        self.student_id = student_id
        self.name = name
        self.availability = availability  # set of time strings

#takes a list of leaders and a list of students and converts them to a CSP
class SectionAssignmentLeadersCSP:
    def __init__(self, leaders: list, students: list):
        self.leaders = leaders
        self.students = students

    def to_csp(self, times: set | None = None):
        # Vars- one per leader, one per student
        leader_vars = [l.leader_id for l in self.leaders]
        student_vars = [s.student_id for s in self.students]
        variables = set(leader_vars + student_vars)

        # Domains- one per leader, one per student
        domains = defaultdict(set)
        #union_times is the set of all times that any leader or student is available
        union_times = set()
        for l in self.leaders:
            for t in l.availability:
                union_times.add(t)
                domains[l.leader_id].add(t)
        for s in self.students:
            for t in s.availability:
                union_times.add(t)
                domains[s.student_id].add(t)
        if times is None:
            times = union_times
        #constraints is list of constraints that must be satisfied
        constraints = []

        # All diff over leaders -> pairwise not-equal between leader variables 
        # this means that no two leaders can be assigned to the same time
        for i in range(len(leader_vars)):
            for j in range(i + 1, len(leader_vars)):
                constraints.append(NotEqualConstraint(leader_vars[i], leader_vars[j]))

        # Student requires leader at each time  - no students can be assigned to a time without a leader
        #tuple[any, ...] means any student can be assigned to any time
        student_scope = tuple(student_vars)
        leader_scope = tuple(leader_vars)
        for t in times:
            constraints.append(StudentRequiresLeaderConstraint(student_scope, leader_scope, t))

        # Size band per time: n/k +- 1 - idea for this constraint from Cursor Agent
        # this means that the section size is not too small or too large
        # n is the number of students, k is the number of leaders
        # base is the average section size
        # min_size is the minimum section size
        # max_size is the maximum section size
        n = len(self.students)
        k = max(1, len(self.leaders))
        base = n // k
        min_size = max(0, base - 1)
        max_size = base + 1
        for t in times:
            constraints.append(SectionSizeBoundsConstraint(student_scope, leader_scope, t, min_size, max_size))

        return ConstraintSatisfactionProblem(variables, domains, constraints)

     #solve the problem using the CSP (**solver_opts is a dictionary of solver options, and the ** is a way to pass in key-value pairs as arguments)
    def solve(self, **solver_opts):
        csp = self.to_csp()
        return csp.solve()

    #render the assignment as a list of text grouping leaders by time and students by time
    def render(self, assignment: dict) -> list:
        # Group by time, show leader and students
        leader_by_id = {l.leader_id: l for l in self.leaders}
        student_by_id = {s.student_id: s for s in self.students}
        by_time = defaultdict(lambda: {"leaders": [], "students": []})
        for var, val in assignment.items():
            if var in leader_by_id:
                by_time[val]["leaders"].append(leader_by_id[var].name)
            elif var in student_by_id:
                by_time[val]["students"].append(student_by_id[var].name)

        #day_key is a function that takes a time string and returns a tuple of the D:H:M
        def day_key(t: str):
            #try to split time string into a day and a time
            try:
                day, hm = t.split(" ", 1)
                order = {"Mon":0,"Tue":1,"Wed":2,"Thu":3,"Fri":4,"Sat":5,"Sun":6}
                return (order.get(day, 7), hm)
            except Exception:
                return (7, t)

        lines = [] #list of lines to return
        #sort the times by the day and hour and minute, and the info about the leaders and students assigned to that time
        for t, group in sorted(by_time.items(), key=lambda kv: day_key(kv[0])):
            leaders = group["leaders"]
            students = sorted(group["students"])
            leader_label = leaders[0] if leaders else "(none)"
            lines.append(f"=== {t} ===")
            lines.append(f"Leader: {leader_label}")
            lines.append(f"Students ({len(students)}):")
            for s in students:
                lines.append(f"  - {s}")
            lines.append("")
        if not lines:
            lines.append("(no assignments)")
        return lines


