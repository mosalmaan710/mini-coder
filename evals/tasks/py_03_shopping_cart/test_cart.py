from cart import add_item

a = add_item("apple")
b = add_item("bread")
assert a == ["apple"], a
assert b == ["bread"], b
c = add_item("milk", ["eggs"])
assert c == ["eggs", "milk"], c
print("all tests passed")
