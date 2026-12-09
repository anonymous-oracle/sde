class Node:
    def __init__(self, value):
        self.value = value
        self.next = None       # None means: no next node

class LinkedList:
    def __init__(self):
        self.head: Node = None

    def push_front(self, v):
        new_node = Node(v)
        if not self.head:
            self.head = new_node
        else:
            new_node.next = self.head
            self.head = new_node
    def to_list(self):
        nodes = []
        curr:Node = self.head
        while curr != None:
            nodes.append(curr.value)
            curr = curr.next
        return nodes

    def remove_first(self, v):
        if not self.head:
            return False
        curr = self.head
        prev = None
        while curr != None:
            if self.head and self.head.value == v:
                self.head = self.head.next
                return True
            elif curr.value == v:
                prev.next = curr.next
                return True
            prev = curr
            curr = curr.next
        return False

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