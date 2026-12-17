public class TestArrayUtils {
    public static void main(String[] args) {
        if (ArrayUtils.sum(new int[]{1, 2, 3}) != 6) { System.out.println("FAIL"); System.exit(1); }
        if (ArrayUtils.sum(new int[]{}) != 0) { System.out.println("FAIL empty"); System.exit(1); }
        System.out.println("all tests passed");
    }
}
