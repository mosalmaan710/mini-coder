public class TestReverse {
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
