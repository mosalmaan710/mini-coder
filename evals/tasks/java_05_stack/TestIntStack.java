public class TestIntStack {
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
