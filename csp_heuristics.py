#Noah Larbalestier
#CS 76 25F
#PA4 - Professor Soroush Vosoughi

#This file implements the csp_heuristics module, which is used to select the next unassigned variable, order the domain values, and get the neighbors of a variable.

#imports
from collections import defaultdict
from Constraint import BinaryConstraint, AtMostCapacityConstraint

# select the next unassigned variable
# MRV heuristic: pick unassigned var with smallest domain
def select_unassigned_variable(self, assignment: defaultdict):
    unassigned = [v for v in self.variables if v not in assignment]
    if not unassigned:
        return None
    # if heuristics disabled, pick arbitrary
    if not self.enable_mrv and not self.enable_degree:
        return next(iter(unassigned))
    # degree over unassigned neighbors
    def degree(var: str) -> int:
        count = 0
        for n in self.neighbors(var):
            if n not in assignment:
                count += 1
        return count
    if self.enable_mrv and self.enable_degree:
        return min(unassigned, key=lambda v: (len(self.domains[v]), -degree(v)))
    if self.enable_mrv:
        return min(unassigned, key=lambda v: len(self.domains[v]))
    # degree only
    return max(unassigned, key=lambda v: degree(v))
   

#we can order the domain values in a variety of ways to make the search more efficient (remoeves the n! term)
#LCV heuristic: order domain values by the number of conflicts they cause with unassigned neighbors

def order_domain_values(self, variable, assignment: defaultdict):

    # pref vals which eliminate the fewest options for neighbors; breaks ties w/ remaining capacity
    values = list(self.domains.get(variable, []))
    if not self.enable_lcv:
        return values

    #helper to get remaining capacity for a value
    def remaining_capacity_for(value):
        # find any AtMostCapacityConstraint touching var for this value
        best = None
        for c in self.constraints_by_var.get(variable, []):
            if isinstance(c, AtMostCapacityConstraint) and value == c.section_value:

                count = 0
                for v in c.scope:
                    if v in assignment and assignment[v] == value:
                        count += 1
                #remaining capacity is the capacity minus the number of assigned vars
                rem = c.capacity - count
                best = rem if best is None else max(best, rem)
                
        return best if best is not None else 10**9


    #helper to count conflicts with unassigned neighbors
    def conflicts_for(value):
        total_conflicts = 0
        for nbr in self.neighbors(variable):
            if nbr in assignment:
                continue
            supported = 0
            nbr_domain = self.domains[nbr] #get the domain of the neighbor
            #if the domain is empty, continue
            if not nbr_domain:
                continue
            constraints = self.binary_constraints_between(variable, nbr)
            if not constraints:
                # no bin rel; no problem
                continue

            for y in nbr_domain:
                ok = True #assume value is supported by the constraints, chekc if otherwise
                pair_assign = {variable: value, nbr: y}
                for c in constraints:
                    if not c.is_satisfied(pair_assign):
                        ok = False
                        break

                if ok: #if the value is supported by the constraints
                    supported += 1 #inc count of supported values
            total_conflicts += (len(nbr_domain) - supported) 
        return total_conflicts

    # we can use a sorted list of vals and conflcits to order the values i.e, LCV
    scores = [] #list of tuples (conflicts, remaining capacity, value)
    for v in values:
        scores.append((conflicts_for(v), -remaining_capacity_for(v), v))
    scores.sort()
    return [v for _, __, v in scores]
    
#get the neighbors of a variable based on constraints
#in map coloring problem neighbor is very literal, but in other problems it might not be
def neighbors(self, var: str) -> set:
    result = set()
    for c in self.constraints_by_var.get(var, []):
        if isinstance(c, BinaryConstraint):
            a, b = c.scope
            other = b if a == var else a
            result.add(other)
    return result

#get binary constraints between two variables
#diffrent from neighbors explicitly
def binary_constraints_between(self, a: str, b: str) -> list:
    result = []
    for c in self.constraints_by_var.get(a, []):
        if isinstance(c, BinaryConstraint) and b in c.scope:
            result.append(c)
    return result

