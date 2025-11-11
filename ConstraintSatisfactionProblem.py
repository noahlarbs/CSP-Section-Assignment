#Noah Larbalestier
#CS 76 25F
#PA4 - Professor Soroush Vosoughi

#This file contains the ConstraintSatisfactionProblem class module, which is the main class for the CSP. It uses heursitics from the csp_heuristics module 
# to select the next unassigned variable, order the domain values, and get the neighbors of a variable. It also uses the ac3 algorithm to enforce arc consistency.
# it also uses fwd chekcing to prune variable domains for assignment efficiency.

#imports
from collections import defaultdict, deque
from Constraint import Constraint, BinaryConstraint, NotEqualConstraint, AtMostCapacityConstraint
from csp_heuristics import select_unassigned_variable as _select_unassigned_variable
from csp_heuristics import order_domain_values as _order_domain_values
from csp_heuristics import neighbors as _neighbors
from csp_heuristics import binary_constraints_between as _binary_constraints_between

#we have varoous ways to constrain, and various ways to propagate. --> mske constrsints modular to capture 
#unary, binary, n-ary constraints? how to propagate them? different algorithms?

#CSP class
class ConstraintSatisfactionProblem:
    #constructor - takes variables, domains, and constraints. also takes toggles for heuristics and inference.
    def __init__(self, variables: set, domains: defaultdict, constraints,
                 enable_mrv: bool = True,
                 enable_degree: bool = True,
                 enable_lcv: bool = True,
                 enable_ac3: bool = True,
                 enable_forward_check: bool = True):

        self.variables = variables
        #copy domains for pruning
        copied_domains = defaultdict(set)
        for v in variables:
            copied_domains[v] = set(domains.get(v, set()))
        self.domains = copied_domains

        # heuristic/inference toggles
        self.enable_mrv = enable_mrv
        self.enable_degree = enable_degree
        self.enable_lcv = enable_lcv
        self.enable_ac3 = enable_ac3
        self.enable_forward_check = enable_forward_check

        self.nodes_explored = 0
        # index constraints by variable, uses a defaultdict of lists
        self.constraints_by_var = defaultdict(list)

        #handle diff types of constraints
        if isinstance(constraints, dict): 
            #convert mapping provided into notequal objs
            seen = set()
            for a, neighbors in constraints.items(): #a is the variable, neighbors is the set of variables it cant be the same as   
                for b in neighbors:
                    if a == b:
                        continue
                    key = tuple(sorted((a, b)))
                    if key in seen:
                        continue
                    if a in self.variables and b in self.variables:
                        self.add_constraint(NotEqualConstraint(a, b))
                        seen.add(key)

        #handle other types of constraints
        elif isinstance(constraints, (list, tuple)):
            for c in constraints:
                self.add_constraint(c)
        else:
            pass

    # see if a value assignment is consistent with the constraints
    # assignment is a dict of variable: value that have already been assigned
    # thus, we check if neighbor in assignment and can tell if value is the same, meaning inconsistent
    #CONSISTENCY CHECKER, generalized via constraint objects
    def inference(self, variable, value, assignment: dict): 
        assignment[variable] = value
        #try to satisfy
        try:
            for c in self.constraints_by_var.get(variable, []):
                if not c.is_satisfied(assignment):
                    return False
            return True
        finally: #clean the assignment dict if fail to satisfy constraints
            del assignment[variable]
    
    def __str__(self):
        return f"Variables: {self.variables}, Domains: {dict(self.domains)}, Constraints: <indexed>"
    #handle diff kidns of constraints? 

    def propagate(self):
        #placeholder for future constraint prop methods
        pass

    #search
    def backtrack(self, assignment: dict | None = None): #assignment is a dict of variable: value already been assigned
        if assignment is None:
            assignment = {}

        if self.is_complete(assignment):
            return assignment

        #select the next unassigned variable
        variable = self.select_unassigned_variable(assignment)
        if variable is None:
            return None

        # node counter (for diagnostics)
        self.nodes_explored += 1
        #try all values in the domain
        for value in self.order_domain_values(variable, assignment):
            if self.inference(variable, value, assignment):
                assignment[variable] = value
                #pruned is a dict of variable: values that have been pruned from the domain
                #forward check prunes the domain of the var, if the value is not supported by the constraints is removed
                pruned = None
                if self.enable_forward_check:
                    pruned = self.forward_check(variable, assignment)
                else:
                    pruned = {}
                if pruned is not None:
                    result = self.backtrack(assignment)
                    if result is not None:
                        return result
                self.restore(pruned)
                del assignment[variable]

        return None

    # Heuristics
    # select the next unassigned variable
    # MRV heuristic: pick unassigned var with smallest domain
    def select_unassigned_variable(self, assignment: defaultdict):
        return _select_unassigned_variable(self, assignment)
   

    def solve(self):
        # reset diagnostics
        self.nodes_explored = 0
        # arc consistency on binary constraints before search
        if self.enable_ac3:
            if not self.ac3():
                return None
        return self.backtrack({})



 #can order the domain values in ways to make the search more efficient (remoeves the n! term)
 #LCV heuristic: order domain values by the number of conflicts they cause with unassigned neighbors

    def order_domain_values(self, variable, assignment: defaultdict):
        return _order_domain_values(self, variable, assignment)
    
    #check if the assignment is complete
    def is_complete(self, assignment: dict):
        return len(assignment) == len(self.variables)

    def add_constraint(self, constraint: Constraint):
        for v in constraint.scope:
            self.constraints_by_var[v].append(constraint)

    # graph fcns
    #get the neighbors of a variable based on constraints
    #in map coloring problem neighbor is very literal, but in other problems it might not be
    def neighbors(self, var: str) -> set:
        return _neighbors(self, var)

    #get binary constraints between two variables
    #diffrent from neighbors explicitly
    def binary_constraints_between(self, a: str, b: str) -> list:
        return _binary_constraints_between(self, a, b)

    #Inference/Prop - also support for section assn (via capacity)
    #forward checking prunes domain of a variable if val is not allowed
    #makes search more effificnt by reducing space
    #only looks at immediate neighbors of the variable
    
    def forward_check(self, var: str, assignment: dict):
        pruned = defaultdict(list)
        value = assignment[var]
        #for each neighbor, check if the value is allowed
        for nbr in self.neighbors(var):
            if nbr in assignment:
                continue
            #get the binary constraints between the var and neighbor
            constraints = self.binary_constraints_between(var, nbr)
            to_remove = []

            for y in self.domains[nbr]:
                supported = True
                
                for c in constraints:
                    pair_assign = {var: value, nbr: y}
                    if not c.is_satisfied(pair_assign):
                        supported = False
                        break

                if not supported:
                    to_remove.append(y)

            #if the val is not allowed, remove from the domain
            if to_remove:
                for y in to_remove:
                    self.domains[nbr].remove(y)
                    pruned[nbr].append(y)
                #if the domain is empty, return None
                if not self.domains[nbr]:
                    self.restore(pruned)
                    return None

        # capacity-aware prune
        for c in self.constraints_by_var.get(var, []):
            if isinstance(c, AtMostCapacityConstraint):
                if value != c.section_value:
                    continue
                #count assigned vars in scope to this section value
                count = 0
                for v in c.scope:
                    if v in assignment and assignment[v] == c.section_value:
                        count += 1
                # if over-capacity -> fail
                if count > c.capacity:
                    self.restore(pruned)
                    return None
                # reached capacity, prune value from other unassigned vars in scope
                if count == c.capacity:
                    for v in c.scope:
                        if v in assignment:
                            continue
                        if c.section_value in self.domains[v]:
                            self.domains[v].remove(c.section_value)
                            pruned[v].append(c.section_value)
                            if not self.domains[v]:
                                self.restore(pruned)
                                return None
        return pruned

    #restore the domain of a var if it was pruned
    def restore(self, pruned):
        if not pruned:
            return
        for v, values in pruned.items():
            self.domains[v].update(values)

  # AC-3 algo
    def ac3(self) -> bool:
        
        # for ea directed arc (Xi -> Xj), we ensure for each value x domain of Xi, there ex. some y in domain Xj 
        # st all binary consraints between Xi and Xj are satisfied.
        # there exists SOME value y in D(Xj) such that ALL binary constraints between Xi and Xj are satisfied.
        # else, we remove x from the domain of Xi and reconsider neighbors(walk back)
    
        queue = deque()
        for v in self.variables:
            #add all arcs to the queue
            for n in self.neighbors(v):
                queue.append((v, n))
        while queue:
            #get the next arc from the queue
            Xi, Xj = queue.popleft()

            if self.walk_back(Xi, Xj):
                if not self.domains[Xi]:
                    #inconsistent search problem
                    print("Inconsistent search problem")
                    return False
                #add all neighbors of Xi to the queue
                for Xk in self.neighbors(Xi):
                    if Xk != Xj:
                        queue.append((Xk, Xi))
        return True

    #walk back algo for arc consistency
    def walk_back(self, Xi: str, Xj: str) -> bool:
        #removes vals fromthe domain of Xi not supported  by domain of Xj, failing to satisfy the binary constraint
        revised = False
        constraints = self.binary_constraints_between(Xi, Xj)
        if not constraints:
            return False
        #remove vals from domain of Xi not supported by domain of Xj
        to_remove = []
        for x in list(self.domains[Xi]):
            supported = False
            for y in self.domains[Xj]:
                pair_assign = {Xi: x, Xj: y}
                ok = True
                for c in constraints:
                    if not c.is_satisfied(pair_assign):
                        ok = False
                        break
                if ok:
                    supported = True
                    break
            if not supported:
                to_remove.append(x)
        if to_remove:
            for x in to_remove:
                self.domains[Xi].remove(x)
            revised = True
        return revised
