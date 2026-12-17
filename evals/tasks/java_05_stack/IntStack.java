public class IntStack {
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
