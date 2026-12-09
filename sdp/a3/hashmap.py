class HashTable:

    def __init__(self, m=8, resizing=False):
        self.m = m
        self.buckets = [[] for i in range(self.m)]
        self.resizing = resizing
        self.n = 0

    @property
    def resize(self):
        return self.n/self.m > 0.75

    @property
    def len(self):
        return self.n
    
    def set(self, key, value):
        bucket = hash(key) % self.m
        exists = False
        for k, v in self.buckets[bucket]:
            if k==key:
                idx = self.buckets[bucket].index((k, v))
                self.buckets[bucket][idx] = (key, value)
                exists = True
                break
        if not exists:
            self.buckets[bucket].append((key, value))
            self.n += 1
        if self.resize and self.resizing:
            new_m = self.m * 2
            new_buckets = [[] for i in range(new_m)]
            for bucket in self.buckets:
                for k, v in bucket:
                    new_bucket = hash(k) % new_m
                    new_buckets[new_bucket].append((k, v))
            self.buckets = new_buckets
            self.m = new_m

    def get(self, key):
        bucket = hash(key) % self.m
        for k, v in self.buckets[bucket]:
            if k==key:
                return v
        return None

    def remove(self, key):
        bucket = hash(key) % self.m 
        key_found = False
        value = None
        for k, v in self.buckets[bucket]:
            if k==key:
                key_found = True
                value = v
                break
        if key_found:
            idx=self.buckets[bucket].index((key, value))
            self.buckets[bucket].pop(idx)
            self.n -= 1

if __name__ == "__main__":
    h = HashTable(5)
    h.set(12, "a"); h.set(7, "b"); h.set(20, "c")
    print(h.get(12), h.get(7), h.get(20))   # a b c
    h.set(7, "B")
    print(h.get(7))                         # B
    h.remove(12)
    print(h.get(7))                         # B
    for key in (12, 99):
        try:
            h.get(key)
        except KeyError:
            print("missing", key)           # missing 12, then missing 99