#Noah Larbalestier
#CS 76 25S
#PA4 - Professor Soroush Vosoughi

#This file contains the Constraint class module, which is the base class for all constraints. 
# It also contains the UnaryConstraint, BinaryConstraint, NotEqualConstraint, noOverlapConstraint, NaryConstraint, and AtMostCapacityConstraint classes.
#constraints use some kind of predicate pred which handles partial assns., i.e, lambda xv, yv: xv != yv

#imports


class Constraint:
    def __init__(self, scope: tuple[str]):
        self.scope = scope  # vars in this constraint
#is satisfied, supercedes actual satisfied logic
    def is_satisfied(self, assignment: dict) -> bool:
        #True if either:
        # - not all vars in scope are assigned yet (cannot be violated yet), or
        # - all assigned and pred holds.
        raise NotImplementedError

    #True if the constraint affects the variable
    def affects(self, var: str):
        return var in self.scope
    
#constraint that affects one variable
class UnaryConstraint(Constraint):
    def __init__(self, var: str, pred):
        super().__init__((var,))
        self.pred = pred

    def is_satisfied(self, assignment: dict) -> bool:
        if self.scope[0] not in assignment:
            return True
        return self.pred(assignment[self.scope[0]])

#constraint that affects two variables, a relationship between them
class BinaryConstraint(Constraint):
    def __init__(self, x: str, y: str, pred):
        super().__init__((x, y))
        self.pred = pred  # e.g., lambda xv, yv: xv != yv

    def is_satisfied(self, assignment: dict) -> bool:
        x, y = self.scope
        if x not in assignment or y not in assignment:
            return True
        return self.pred(assignment[x], assignment[y])
        
#constraint that affects two variables, a relationship between them, they are not equal
# this is a specific type of binary constraint
# needed for i.e, map coloring problem where regions cannot be the same color
class NotEqualConstraint(BinaryConstraint):
    def __init__(self, x: str, y: str):
        # symmetric inequality between x and y
        super().__init__(x, y, lambda xv, yv: xv != yv)
        

#for circuit board layout problem
#constraint that affects two variables, a relationship between them, they are not equal
class noOverlapConstraint(BinaryConstraint):
    def __init__(self, a: str, b: str, size_a: tuple, size_b: tuple):
        wa, ha = size_a
        wb, hb = size_b
        def over(pos_a, pos_b):
            xa, ya = pos_a
            xb, yb = pos_b
            # Two rects dont overlap iff at least one
            # of holds:
            # a left of b, or b left of a
            # a below b, or b below a
            return (xa + wa <= xb) or (xb + wb <= xa) or (ya + ha <= yb) or (yb + hb <= ya)
        super().__init__(a, b, over)


# N number constraint (i.e, capacities, group constraints)
# the pred here is a function that takes some assn and returns a boolean
class NaryConstraint(Constraint):
    def __init__(self, scope: tuple, pred):
        super().__init__(scope)
        self.pred = pred

    def is_satisfied(self, assignment: dict) -> bool:
        # uses the pred which must handle assignments, i.e, lambda assn: bool
        return self.pred(assignment)


# at most capacity constraint - used for circuit board layout problem
# constraint that affects multiple variables, a relationship between them-- sum of the variables is less than or equal to a capacity
#the pred here is a function that takes some assn and returns a boolean
class AtMostCapacityConstraint(NaryConstraint):
    def __init__(self, scope: tuple, section_value, capacity: int):
        #scope here mgiht be a tuple of students, i.e, (student1, student2, student3) for a section
        self.section_value = section_value
        self.capacity = capacity

        def pred(assignment: dict):
            # Count assigned vars in scope equal to this section value-- must not exceed capacity
            count = 0
            for var in scope:
                if var in assignment and assignment[var] == self.section_value:
                    count += 1
                    if count > self.capacity:
                        return False

            return True
        super().__init__(scope, pred)

# lower-bound capacity constraint (at least)
class AtLeastCapacityConstraint(NaryConstraint):

    def __init__(self, scope: tuple, section_value, min_size: int):
        self.section_value = section_value
        self.min_size = min_size

        def pred(assignment: dict):
            # Only enforce when all vars assigned to this scope,
            # otherwise allow partial, unless is impossible to meet the minimum.
            assigned = 0
            unassigned_potential = 0

            for var in scope:
                if var in assignment:
                    if assignment[var] == self.section_value:
                        assigned += 1
                else:
                    # var is unassigned; potential to meet min remains
                    unassigned_potential += 1

            if assigned >= self.min_size:
                return True
            # if even assigning all remaining cannot reach minimum -> fail early
            return (assigned + unassigned_potential) >= self.min_size
        super().__init__(scope, pred)

# ensure that if any student picks a time, some leader also picks that time - idea for this constraint from Cursor Agent
class StudentRequiresLeaderConstraint(NaryConstraint):

    def __init__(self, student_scope: tuple, leader_scope: tuple, time_value):
        self.time_value = time_value
        self.student_scope = student_scope
        self.leader_scope = leader_scope

        def pred(assignment: dict):
            any_student_at_time = any((s in assignment and assignment[s] == self.time_value) for s in self.student_scope)
            if not any_student_at_time:
                return True

            # require at least one leader at the same time (leaders are separate variables)
            for l in self.leader_scope:
                if l in assignment and assignment[l] == self.time_value:
                    return True
            return False
        super().__init__(student_scope + leader_scope, pred)

# enforce section size band per time with partial-awareness - idea for this constraint from Cursor Agent
class SectionSizeBoundsConstraint(NaryConstraint):

    def __init__(self, student_scope: tuple, leader_scope: tuple, time_value, min_size: int, max_size: int):
        self.time_value = time_value
        self.student_scope = student_scope
        self.leader_scope = leader_scope
        self.min_size = min_size
        self.max_size = max_size

        def pred(assignment: dict):
            # upper bound: assigned students at time cant exceed max_size
            assigned_students = [s for s in self.student_scope if s in assignment and assignment[s] == self.time_value]
            if len(assigned_students) > self.max_size:

                return False
            # lower bound: if a leader is assigned to this time, ensure is still possible to reach min_size
            leader_present = any((l in assignment and assignment[l] == self.time_value) for l in self.leader_scope)
            if not leader_present:
                return True

            # compute potential students remaining who could still choose this time
            unassigned_possible = 0
            for s in self.student_scope:
                if s not in assignment:
                    #assume any unassigned student could still pick this time if it remains in their domain at solve-time
                    #cannot read domains here, so only do a weak check for if its possible
                    unassigned_possible += 1

            # if even with all remaining lower bound can't be met -> fail early
            if len(assigned_students) + unassigned_possible < self.min_size:
                return False
            return True
        super().__init__(student_scope + leader_scope, pred)