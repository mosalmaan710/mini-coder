public class TestPrime {
    public static void main(String[] args) {
        int[] primes = {2, 3, 5, 7, 13, 97, 7919};
        int[] notPrimes = {-7, 0, 1, 4, 9, 15, 100, 7917};
        for (int p : primes) if (!PrimeUtils.isPrime(p)) { System.out.println("FAIL " + p); System.exit(1); }
        for (int q : notPrimes) if (PrimeUtils.isPrime(q)) { System.out.println("FAIL " + q); System.exit(1); }
        System.out.println("all tests passed");
    }
}
