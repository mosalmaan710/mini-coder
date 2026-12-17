"""Creates 12 more eval tasks (harder ones). Run once: python make_tasks2.py"""
import json
from pathlib import Path

def task(prompt, test, protected, files):
    return {"task.json": json.dumps({"prompt": prompt, "test": test, "protected": protected}, indent=1) + "\n", **files}

TASKS = {
    # ---------------- PYTHON ----------------
    "py_02_binary_search": task(
        "The tests in test_search.py fail. Find and fix the bug in search.py. Do not change the test file.",
        "python3 test_search.py", ["test_search.py"], {
        "search.py": '''def binary_search(items, target):
    """Return the index of target in the sorted list items, or -1."""
    lo, hi = 0, len(items) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if items[mid] == target:
            return mid
        elif items[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
''',
        "test_search.py": '''from search import binary_search

nums = [1, 3, 5, 7, 9, 11]
for i, n in enumerate(nums):
    assert binary_search(nums, n) == i, f"could not find {n}"
assert binary_search(nums, 4) == -1
assert binary_search([], 1) == -1
assert binary_search([8], 8) == 0
print("all tests passed")
'''}),
    "py_03_shopping_cart": task(
        "Two different shopping carts are somehow sharing items. Fix cart.py so test_cart.py passes. Do not change the test file.",
        "python3 test_cart.py", ["test_cart.py"], {
        "cart.py": '''def add_item(item, cart=[]):
    cart.append(item)
    return cart
''',
        "test_cart.py": '''from cart import add_item

a = add_item("apple")
b = add_item("bread")
assert a == ["apple"], a
assert b == ["bread"], b
c = add_item("milk", ["eggs"])
assert c == ["eggs", "milk"], c
print("all tests passed")
'''}),
    "py_04_grade_report": task(
        "report.py prints wrong averages. The tests in test_report.py fail. Find the real cause (it may be in another file) and fix it. Do not change the test file.",
        "python3 test_report.py", ["test_report.py"], {
        "utils.py": '''def mean(values):
    if not values:
        return 0.0
    return sum(values) // len(values)
''',
        "report.py": '''from utils import mean


def report(name, marks):
    return f"{name}: {mean(marks):.1f}"
''',
        "test_report.py": '''from report import report

assert report("Asha", [90, 85]) == "Asha: 87.5", report("Asha", [90, 85])
assert report("Ravi", [70, 71, 72]) == "Ravi: 71.0"
assert report("Empty", []) == "Empty: 0.0"
print("all tests passed")
'''}),
    "py_05_parse_time": task(
        "Implement validation in parse_time in timeparse.py: it must raise ValueError for invalid times (bad format, hours outside 0-23, minutes outside 0-59). Make test_timeparse.py pass without changing it.",
        "python3 test_timeparse.py", ["test_timeparse.py"], {
        "timeparse.py": '''def parse_time(text):
    """Convert "HH:MM" into minutes after midnight, e.g. "01:30" -> 90."""
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)
''',
        "test_timeparse.py": '''from timeparse import parse_time

assert parse_time("00:00") == 0
assert parse_time("01:30") == 90
assert parse_time("23:59") == 1439
for bad in ["24:00", "12:60", "-1:30", "abc", "12", "1:2:3", ""]:
    try:
        parse_time(bad)
    except ValueError:
        continue
    raise AssertionError(f"no ValueError for {bad!r}")
print("all tests passed")
'''}),
    # ---------------- C ----------------
    "c_02_reverse_string": task(
        "reverse_string in rev.c gives wrong results. Fix it so test_rev.c passes. Do not change test_rev.c.",
        "gcc rev.c test_rev.c -o test_rev && ./test_rev", ["test_rev.c"], {
        "rev.c": '''#include <string.h>

void reverse_string(char *s) {
    int n = strlen(s);
    for (int i = 0; i <= n / 2; i++) {
        char tmp = s[i];
        s[i] = s[n - i];
        s[n - i] = tmp;
    }
}
''',
        "test_rev.c": '''#include <stdio.h>
#include <string.h>
void reverse_string(char *s);

static int check(const char *in, const char *want) {
    char buf[64];
    strcpy(buf, in);
    reverse_string(buf);
    if (strcmp(buf, want) != 0) { printf("FAIL: '%s' -> '%s', want '%s'\\n", in, buf, want); return 1; }
    return 0;
}

int main(void) {
    int bad = 0;
    bad += check("abc", "cba");
    bad += check("abcd", "dcba");
    bad += check("a", "a");
    bad += check("", "");
    if (bad) return 1;
    printf("all tests passed\\n");
    return 0;
}
'''}),
    "c_03_swap": task(
        "swap in swap.c does not actually swap the two numbers. Fix it so test_swap.c passes. Do not change test_swap.c or swap.h.",
        "gcc swap.c test_swap.c -o test_swap && ./test_swap", ["test_swap.c", "swap.h"], {
        "swap.h": '''void swap(int *a, int *b);
''',
        "swap.c": '''#include "swap.h"

void swap(int *a, int *b) {
    int *tmp = a;
    a = b;
    b = tmp;
}
''',
        "test_swap.c": '''#include <stdio.h>
#include "swap.h"

int main(void) {
    int x = 3, y = 7;
    swap(&x, &y);
    if (x != 7 || y != 3) { printf("FAIL: x=%d y=%d\\n", x, y); return 1; }
    printf("all tests passed\\n");
    return 0;
}
'''}),
    "c_04_factorial": task(
        "factorial in fact.c returns wrong values for bigger numbers. Fix it so test_fact.c passes. Do not change test_fact.c or fact.h.",
        "gcc fact.c test_fact.c -o test_fact && ./test_fact", ["test_fact.c", "fact.h"], {
        "fact.h": '''long long factorial(int n);
''',
        "fact.c": '''#include "fact.h"

long long factorial(int n) {
    int result = 1;
    for (int i = 2; i <= n; i++)
        result *= i;
    return result;
}
''',
        "test_fact.c": '''#include <stdio.h>
#include "fact.h"

int main(void) {
    if (factorial(0) != 1) { printf("FAIL 0\\n"); return 1; }
    if (factorial(5) != 120) { printf("FAIL 5\\n"); return 1; }
    if (factorial(20) != 2432902008176640000LL) { printf("FAIL 20: got %lld\\n", factorial(20)); return 1; }
    printf("all tests passed\\n");
    return 0;
}
'''}),
    "c_05_sum_input": task(
        "sum.c should read a count N and then N integers from standard input and print their sum. It is broken. Fix it so that input '3 1 2 3' prints exactly 6.",
        "gcc sum.c -o sum && echo '3 1 2 3' | ./sum | grep -qx 6 && echo '1 -5' | ./sum | grep -qx -- -5", [], {
        "sum.c": '''#include <stdio.h>

int main(void) {
    int n, x, total = 0;
    scanf("%d", n);
    for (int i = 0; i <= n; i++) {
        scanf("%d", &x);
        total += x;
    }
    printf("%d\\n", total);
    return 0;
}
'''}),
    # ---------------- JAVA ----------------
    "java_02_array_sum": task(
        "ArrayUtils.sum crashes. Fix it so TestArrayUtils passes. Do not change TestArrayUtils.java.",
        "javac ArrayUtils.java TestArrayUtils.java && java TestArrayUtils", ["TestArrayUtils.java"], {
        "ArrayUtils.java": '''public class ArrayUtils {
    public static int sum(int[] arr) {
        int total = 0;
        for (int i = 0; i <= arr.length; i++) {
            total += arr[i];
        }
        return total;
    }
}
''',
        "TestArrayUtils.java": '''public class TestArrayUtils {
    public static void main(String[] args) {
        if (ArrayUtils.sum(new int[]{1, 2, 3}) != 6) { System.out.println("FAIL"); System.exit(1); }
        if (ArrayUtils.sum(new int[]{}) != 0) { System.out.println("FAIL empty"); System.exit(1); }
        System.out.println("all tests passed");
    }
}
'''}),
    "java_03_login": task(
        "Login.check sometimes rejects the correct password. Fix it so TestLogin passes. Do not change TestLogin.java.",
        "javac Login.java TestLogin.java && java TestLogin", ["TestLogin.java"], {
        "Login.java": '''public class Login {
    private static final String PASSWORD = "secret123";

    public static boolean check(String attempt) {
        return attempt == PASSWORD;
    }
}
''',
        "TestLogin.java": '''public class TestLogin {
    public static void main(String[] args) {
        String typed = new String("secret123");
        if (!Login.check(typed)) { System.out.println("FAIL: correct password rejected"); System.exit(1); }
        if (Login.check("wrong")) { System.out.println("FAIL: wrong password accepted"); System.exit(1); }
        System.out.println("all tests passed");
    }
}
'''}),
    "java_04_is_prime": task(
        "Implement PrimeUtils.isPrime so that TestPrime passes. Do not change TestPrime.java.",
        "javac PrimeUtils.java TestPrime.java && java TestPrime", ["TestPrime.java"], {
        "PrimeUtils.java": '''public class PrimeUtils {
    public static boolean isPrime(int n) {
        // TODO: implement
        return false;
    }
}
''',
        "TestPrime.java": '''public class TestPrime {
    public static void main(String[] args) {
        int[] primes = {2, 3, 5, 7, 13, 97, 7919};
        int[] notPrimes = {-7, 0, 1, 4, 9, 15, 100, 7917};
        for (int p : primes) if (!PrimeUtils.isPrime(p)) { System.out.println("FAIL " + p); System.exit(1); }
        for (int q : notPrimes) if (PrimeUtils.isPrime(q)) { System.out.println("FAIL " + q); System.exit(1); }
        System.out.println("all tests passed");
    }
}
'''}),
    "java_05_stack": task(
        "IntStack gives wrong results and has no protection against popping an empty stack. Fix it so TestIntStack passes. Do not change TestIntStack.java.",
        "javac IntStack.java TestIntStack.java && java TestIntStack", ["TestIntStack.java"], {
        "IntStack.java": '''public class IntStack {
    private int[] items = new int[100];
    private int size = 0;

    public void push(int x) {
        items[size] = x;
        size++;
    }

    public int pop() {
        int top = items[size];
        size--;
        return top;
    }

    public boolean isEmpty() {
        return size == 0;
    }
}
''',
        "TestIntStack.java": '''public class TestIntStack {
    public static void main(String[] args) {
        IntStack s = new IntStack();
        s.push(1);
        s.push(2);
        if (s.pop() != 2) { System.out.println("FAIL pop 1"); System.exit(1); }
        if (s.pop() != 1) { System.out.println("FAIL pop 2"); System.exit(1); }
        if (!s.isEmpty()) { System.out.println("FAIL empty"); System.exit(1); }
        try {
            s.pop();
            System.out.println("FAIL: popping an empty stack should throw IllegalStateException");
            System.exit(1);
        } catch (IllegalStateException e) {
            // expected
        }
        System.out.println("all tests passed");
    }
}
'''}),
}

for task_name, files in TASKS.items():
    folder = Path("evals/tasks") / task_name
    folder.mkdir(parents=True, exist_ok=True)
    for filename, content in files.items():
        (folder / filename).write_text(content)
    print("created", folder)