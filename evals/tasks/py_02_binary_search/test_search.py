from search import binary_search

nums = [1, 3, 5, 7, 9, 11]
for i, n in enumerate(nums):
    assert binary_search(nums, n) == i, f"could not find {n}"
assert binary_search(nums, 4) == -1
assert binary_search([], 1) == -1
assert binary_search([8], 8) == 0
print("all tests passed")
