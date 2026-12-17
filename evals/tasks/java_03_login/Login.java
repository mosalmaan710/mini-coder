public class Login {
    private static final String PASSWORD = "secret123";

    public static boolean check(String attempt) {
        return attempt == PASSWORD;
    }
}
