from minicoder import tools

tools.write_file("a/b.txt", "hello\nworld\nworld")
print("1)", tools.edit_file("a/b.txt", "hello", "hi"))
print("2)", tools.edit_file("a/b.txt", "banana", "x"))
print("3)", tools.edit_file("a/b.txt", "world", "earth"))
print("4) file now:\n" + tools.read_file("a/b.txt"))
print("5)", tools.run_shell("echo hi && ls && exit 3"))
print("6) tools the AI can use:", list(tools.TOOLS))
print("7) running an endless command, wait about 35 seconds...")
print(tools.run_shell("sleep 40"))
