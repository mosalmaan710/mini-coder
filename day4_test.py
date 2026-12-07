from minicoder import tools

print("1)", tools.write_file("a/b.txt", "hello\nworld"))
print("2) files:\n" + tools.list_files())
print("3) read:\n" + tools.read_file("a/b.txt"))
print("4)", tools.read_file("nope.txt"))

try:
    tools.read_file("../../etc/passwd")
    print("5) DANGER: it read a file outside the workspace!")
except ValueError as e:
    print("5) BLOCKED:", e)