#Noah Larbalestier
#CS 76 25F
#PA4 - Professor Soroush Vosoughi

#This file contains the MinConflictsSolver class module, which is a solver for the constraint satisfaction problem.
#it implements the min-conflicts algorithm to solve the CSP.
#AS OUTLINED ON PAGE 198 OF AIAMA (ch.4)
#works by iteratively picking a random var in conflict and picking a value that minimizes conflicts

#imports
import random
from typing import Dict, Any, List

class MinConflictsSolver:
    def __init__(self, csp):
        self.csp = csp  #expects CSP inst

    def constraints_for(self, var: str):
        return self.csp.constraints_by_var.get(var, [])

    def violated_c(self, constraint, assignment: Dict[str, Any]) -> bool:
        # For min-conflicts assume complete assignments-- constraint.is_satisfied should return False if violate
        return not constraint.is_satisfied(assignment)

    def count_conf(self, var: str, value: Any, assignment: Dict[str, Any]) -> int:
        # temp set var to value and count vio constraints that touch var
        prev = assignment.get(var, None)
        assignment[var] = value
        #try to count vios, revert assn
        try:
            count = 0
            for c in self.constraints_for(var):
                if self.violated_c(c, assignment):
                    count += 1
            return count
        finally:
            assignment[var] = prev

    #get the vars that are in conflict with the assn
    def conf_vars(self, assignment: Dict[str, Any]) -> List[str]:
        conflicted = []
        #loops over all vars and checks if they are in conflict with the assn
        for var in self.csp.variables:
            for c in self.constraints_for(var):
                if self.violated_c(c, assignment):
                    conflicted.append(var)
                    break
        return conflicted

    #initially complete assignment - pick for each var the value with minimal local conflicts given current partial assn
    # we do this in min conflicts to get a good starting point for the search and avoid local minima
    def intitialComplete(self, greedy: bool = True) -> Dict[str, Any]:
        assignment: Dict[str, Any] = {}
        # simple greedy: pick for each var the value with minimal local conflicts 
        for var in self.csp.variables:
            domain_values = list(self.csp.domains[var])
            if not domain_values:
                # fallback to None if domain empty
                assignment[var] = None
                continue
            if greedy:
                best = None
                best_conf = None
                # Use curr partial assn to score (seems quite imperfect??)
                for v in domain_values:
                    conf = self.count_conf(var, v, assignment)
                    if best is None or conf < best_conf:
                        best = v
                        best_conf = conf
                assignment[var] = best
            #if not greedy, pick a random value from the domain
            else:
                assignment[var] = random.choice(domain_values)
        return assignment

    #solve the CSP
    def solve(self, max_steps: int = 10000, p_random: float = 0.0, greedy_init: bool = True):
        #build initial complete 
        current = self.intitialComplete(greedy=greedy_init)
        for _ in range(max_steps):
            conflicted = self.conf_vars(current)
            if not conflicted:
                return current
            #pick a random var in conflict from the partial assn
            var = random.choice(conflicted)
            domain_values = list(self.csp.domains[var])
            #if the domain is empty, continue
            if not domain_values:
                continue
            #if the probability of random is greater than 0 and a random number is less than the probability, pick a random value from the domain
            if p_random > 0.0 and random.random() < p_random:
                current[var] = random.choice(domain_values)
                continue
            # choose value minimizing conflicts
            best_val = None
            best_conf = None
            #loop over all values in the domain and count the conflicts
            for v in domain_values:
                conf = self.count_conf(var, v, current)
                #if the value has less conflicts than the best value, set the best value to the current value
                if best_val is None or conf < best_conf:
                    best_val = v
                    best_conf = conf
            current[var] = best_val
        return None


