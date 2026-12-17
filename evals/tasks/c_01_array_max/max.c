int array_max(int arr[], int n) {
    int best = 0;
    for (int i = 0; i < n; i++) {
        if (arr[i] > best)
            best = arr[i];
    }
    return best;
}
