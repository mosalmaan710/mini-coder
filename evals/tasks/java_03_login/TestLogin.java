public class TestLogin {
    public static void main(String[] args) {
        String typed = new String("secret123");
        if (!Login.check(typed)) { System.out.println("FAIL: correct password rejected"); System.exit(1); }
        if (Login.check("wrong")) { System.out.println("FAIL: wrong password accepted"); System.exit(1); }
        System.out.println("all tests passed");
    }
}
