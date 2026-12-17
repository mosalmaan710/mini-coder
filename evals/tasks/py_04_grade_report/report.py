from utils import mean


def report(name, marks):
    return f"{name}: {mean(marks):.1f}"
