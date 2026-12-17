from report import report

assert report("Asha", [90, 85]) == "Asha: 87.5", report("Asha", [90, 85])
assert report("Ravi", [70, 71, 72]) == "Ravi: 71.0"
assert report("Empty", []) == "Empty: 0.0"
print("all tests passed")
