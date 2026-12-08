class Node:
    def __init__(self, value):
        self.value = value
        self.next = None       # None means: no next node

class LinkedList:
    def __init__(self):
        self.head = None

    def

ll = LinkedList()
ll.push_front(3); ll.push_front(2); ll.push_front(1)
print(ll.to_list())          # [1, 2, 3]
print(ll.remove_first(2))    # True   (middle node)
print(ll.to_list())          # [1, 3]
print(ll.remove_first(1))    # True   (the head)
print(ll.to_list())          # [3]
print(ll.remove_first(9))    # False
print(ll.remove_first(3))    # True   (the only node)
print(ll.to_list())          # []