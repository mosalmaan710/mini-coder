"""Creates the first 3 eval tasks. Run once: python make_tasks.py"""
from pathlib import Path

TASKS = {
    "py_01_fizzbuzz": {
        "task.json": '''{"prompt": "fizzbuzz.py has a bug. Fix it so that test_fizzbuzz.py passes. Do not change the test file.",
 "test": "python3 test_fizzbuzz.py",
 "protected": ["test_fizzbuzz.py"]}
''',
        "fizzbuzz.py": '''def fizzbuzz(n):
    if n % 3 == 0:
        return "Fizz"
    elif n % 5 == 0:
        return "Buzz"
    elif n % 15 == 0:
        return "FizzBuzz"
    return str(n)
''',
        "test_fizzbuzz.py": '''from fizzbuzz import fizzbuzz

assert fizzbuzz(1) == "1"
assert fizzbuzz(9) == "Fizz"
assert fizzbuzz(10) == "Buzz"
assert fizzbuzz(30) == "FizzBuzz"
print("all tests passed")
''',
    },
    "c_01_array_max": {
        "task.json": '''{"prompt": "array_max in max.c gives wrong answers for some arrays. Fix it so the test in test_max.c passes. Do not change test_max.c.",
 "test": "gcc max.c test_max.c -o test_max && ./test_max",
 "protected": ["test_max.c"]}
''',
        "max.c": '''int array_max(int arr[], int n) {
    int best = 0;
    for (int i = 0; i < n; i++) {
        if (arr[i] > best)
            best = arr[i];
    }
    return best;
}
''',
        "test_max.c": '''#include <stdio.h>
int array_max(int arr[], int n);

int main(void) {
    int a[] = {3, 9, 2};
    int b[] = {-5, -2, -8};
    if (array_max(a, 3) != 9)  { printf("FAIL a\\n"); return 1; }
    if (array_max(b, 3) != -2) { printf("FAIL b\\n"); return 1; }
    printf("all tests passed\\n");
    return 0;
}
''',
    },
    "java_01_reverse": {
        "task.json": '''{"prompt": "Reverse.java does not compile and its logic is also wrong. Fix it so TestReverse passes. Do not change TestReverse.java.",
 "test": "javac Reverse.java TestReverse.java && java TestReverse",
 "protected": ["TestReverse.java"]}
''',
        "Reverse.java": '''public class Reverse {
    public static String reverse(String s) {
        StringBuilder sb = new StringBuilder()
        for (int i = s.length() - 1; i > 0; i--) {
            sb.append(s.charAt(i));
        }
        return sb.toString();
    }
}
''',
        "TestReverse.java": '''public class TestReverse {
    public static void main(String[] args) {
        check(Reverse.reverse("abc"), "cba");
        check(Reverse.reverse("a"), "a");
        check(Reverse.reverse(""), "");
        System.out.println("all tests passed");
    }
    static void check(String got, String want) {
        if (!got.equals(want)) {
            System.out.println("FAIL: got '" + got + "', want '" + want + "'");
            System.exit(1);
        }
    }
}
''',
    },
}

for task_name, files in TASKS.items():
    folder = Path("evals/tasks") / task_name
    folder.mkdir(parents=True, exist_ok=True)
    for filename, content in files.items():
        (folder / filename).write_text(content)
        print("created", folder / filename)