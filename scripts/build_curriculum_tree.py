import json
import re
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path("data/processed/algo_adapt")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_FILE = OUT_DIR / "curriculum_tree.json"

# Exact 16-topic hierarchical mind map extracted from user's layout
RAW_TREE = [
    {
        "topic_id": "TOP-ARRAY", "name": "Array", "color": "#6366F1", "prereqs": [],
        "children": [
            {"name": "Two Pointer", "children": [
                {"name": "Opposite ends (left + right)"},
                {"name": "Same direction (fast & slow pointers)"},
                {"name": "Partition / Dutch flag"},
            ]},
            {"name": "Sliding Window", "children": [
                {"name": "Fixed Size"},
                {"name": "Variable Size"},
            ]},
            {"name": "Prefix Based", "children": [
                {"name": "Prefix Sum"},
                {"name": "Prefix XOR"},
                {"name": "2D Prefix"},
            ]},
            {"name": "Kadane's / Subarray", "children": [
                {"name": "Max subarray sum (Kadane's)"},
                {"name": "Max product subarray"},
                {"name": "Subarray with given XOR / sum"},
            ]},
            {"name": "Binary Search", "children": [
                {"name": "Binary search on index"},
                {"name": "Binary search on answer"},
            ]},
        ],
    },
    {
        "topic_id": "TOP-STRING", "name": "String", "color": "#A855F7", "prereqs": ["TOP-ARRAY"],
        "children": [
            {"name": "Sliding Window", "children": [
                {"name": "Longest substring without repeat"},
                {"name": "Minimum window substring"},
                {"name": "Anagram / permutation in string"},
            ]},
            {"name": "Two Pointers", "children": [
                {"name": "Palindrome check"},
                {"name": "Reverse words / characters"},
                {"name": "String compression"},
            ]},
            {"name": "Pattern Matching", "children": [
                {"name": "KMP (failure function)"},
                {"name": "Rabin-Karp (rolling hash)"},
                {"name": "Z-algorithm"},
            ]},
        ],
    },
    {
        "topic_id": "TOP-HASHMAP", "name": "Hash map", "color": "#2563EB", "prereqs": ["TOP-ARRAY"],
        "children": [
            {"name": "Frequency Based"},
            {"name": "Lookup Based"},
            {"name": "Set Based"},
            {"name": "Index Mapping"},
            {"name": "Grouping Pattern"},
        ],
    },
    {
        "topic_id": "TOP-STACK", "name": "Stack", "color": "#10B981", "prereqs": ["TOP-ARRAY"],
        "children": [
            {"name": "Monotonic Stack", "children": [
                {"name": "Increasing"},
                {"name": "Decreasing"},
            ]},
            {"name": "Nearest Element", "children": [
                {"name": "Next Greater"},
                {"name": "Next Smaller"},
                {"name": "Previous Variants"},
            ]},
            {"name": "Range / Span"},
            {"name": "Min / Max Stack"},
            {"name": "Expression Handling"},
            {"name": "Histogram Pattern"},
        ],
    },
    {
        "topic_id": "TOP-QUEUE", "name": "Queue / Deque", "color": "#D97706", "prereqs": ["TOP-ARRAY"],
        "children": [
            {"name": "FIFO Processing"},
            {"name": "Level-wise Processing"},
            {"name": "Circular Queue Pattern"},
            {"name": "Deque Based"},
        ],
    },
    {
        "topic_id": "TOP-LINKEDLIST", "name": "Linked List", "color": "#EAB308", "prereqs": ["TOP-ARRAY"],
        "children": [
            {"name": "Pointer Techniques", "children": [
                {"name": "Fast-Slow"},
                {"name": "Cycle Detection"},
                {"name": "Finding Middle"},
            ]},
            {"name": "Reversal", "children": [
                {"name": "Full Reverse"},
                {"name": "Partial (k-group)"},
            ]},
            {"name": "Merge Lists"},
        ],
    },
    {
        "topic_id": "TOP-TREES", "name": "Trees", "color": "#E11D48", "prereqs": ["TOP-LINKEDLIST", "TOP-QUEUE", "TOP-RECURSION"],
        "children": [
            {"name": "Traversal", "children": [
                {"name": "DFS (Pre / In / Post order)"},
                {"name": "BFS (Level Order / zigzag / right side view)"},
            ]},
            {"name": "Recursion Patterns", "children": [
                {"name": "Top Down approach"},
                {"name": "Bottom Up approach"},
            ]},
            {"name": "Path Based", "children": [
                {"name": "Max path sum"},
                {"name": "Diameter / Height / Depth"},
            ]},
            {"name": "BST (Binary Search Tree)"},
        ],
    },
    {
        "topic_id": "TOP-RECURSION", "name": "Recursion", "color": "#7C3AED", "prereqs": ["TOP-ARRAY"],
        "children": [
            {"name": "Backtracking", "children": [
                {"name": "Exploration", "children": [
                    {"name": "Decision Tree"},
                    {"name": "Choose-Explore-Unchoose"},
                    {"name": "Subsets (power set)"},
                    {"name": "Permutations / Combinations (nCr)"},
                    {"name": "Word search on grid"},
                    {"name": "Palindrome partitioning"},
                ]},
                {"name": "Pruning / State Tracking"},
            ]},
            {"name": "Divide & Conquer", "children": [
                {"name": "Merge sort pattern"},
                {"name": "Quick select (Kth largest)"},
                {"name": "Count inversions"},
            ]},
        ],
    },
    {
        "topic_id": "TOP-HEAP", "name": "Heap", "color": "#0D9488", "prereqs": ["TOP-TREES"],
        "children": [
            {"name": "Top K / Kth Element / K closest points"},
            {"name": "Greedy + Heap", "children": [
                {"name": "Task scheduler"},
                {"name": "Meeting rooms"},
                {"name": "Reorganize string"},
                {"name": "Huffman encoding"},
            ]},
            {"name": "K-way Merge"},
        ],
    },
    {
        "topic_id": "TOP-GRAPHS", "name": "Graphs", "color": "#A16207", "prereqs": ["TOP-TREES", "TOP-QUEUE", "TOP-HEAP"],
        "children": [
            {"name": "Traversal", "children": [
                {"name": "BFS"},
                {"name": "DFS"},
            ]},
            {"name": "Cycle Detection", "children": [
                {"name": "Directed"},
                {"name": "Undirected"},
            ]},
            {"name": "Topological Sort", "children": [
                {"name": "Topological Sort (BFS / DFS)"},
                {"name": "Kahn's algorithm (BFS in-degree)"},
                {"name": "DFS-based topo sort"},
            ]},
            {"name": "Shortest Path", "children": [
                {"name": "Dijkstra"},
                {"name": "Bellman-Ford"},
                {"name": "Floyd-Warshall (all pairs)"},
            ]},
            {"name": "Spanning Tree", "children": [
                {"name": "Kruskal"},
                {"name": "Prims"},
            ]},
            {"name": "Union-Find (DSU) Detect cycle in undirected"},
            {"name": "Bipartite / Multi-source BFS / 0-1 BFS"},
        ],
    },
    {
        "topic_id": "TOP-TRIE", "name": "Trie", "color": "#9F1239", "prereqs": ["TOP-STRING", "TOP-TREES"],
        "children": [
            {"name": "Prefix Based", "children": [
                {"name": "Insert / Search"},
                {"name": "Prefix Match"},
            ]},
            {"name": "Bitwise Trie"},
        ],
    },
    {
        "topic_id": "TOP-DP", "name": "Dynamic Programming", "color": "#64748B", "prereqs": ["TOP-RECURSION", "TOP-ARRAY"],
        "children": [
            {"name": "Core", "children": [
                {"name": "1D DP"},
                {"name": "2D DP"},
            ]},
            {"name": "Transition Type", "children": [
                {"name": "Linear DP"},
                {"name": "Grid DP"},
                {"name": "Decision DP"},
            ]},
            {"name": "Pattern Types", "children": [
                {"name": "Knapsack"},
                {"name": "Sequence DP"},
                {"name": "Partition DP"},
                {"name": "Interval DP"},
            ]},
            {"name": "Advanced", "children": [
                {"name": "Bitmask DP"},
                {"name": "Digit DP"},
                {"name": "DP on Trees"},
            ]},
            {"name": "Optimization", "children": [
                {"name": "Memoization"},
                {"name": "Tabulation"},
            ]},
        ],
    },
    {
        "topic_id": "TOP-GREEDY", "name": "Greedy", "color": "#C026D3", "prereqs": ["TOP-SORTING", "TOP-HEAP"],
        "children": [
            {"name": "Interval Greedy", "children": [
                {"name": "Activity Selection"},
                {"name": "Non-overlapping Intervals"},
                {"name": "Minimum Removals"},
            ]},
            {"name": "Scheduling Greedy", "children": [
                {"name": "Deadline Based Scheduling"},
                {"name": "Profit Based Selection"},
            ]},
            {"name": "Resource Allocation", "children": [
                {"name": "Minimum Platforms / Rooms"},
                {"name": "Meeting Rooms"},
            ]},
            {"name": "Jump Game Pattern"},
            {"name": "Huffman / Merge Cost"},
        ],
    },
    {
        "topic_id": "TOP-BIT", "name": "Bit Manipulation", "color": "#1D4ED8", "prereqs": ["TOP-ARRAY"],
        "children": [
            {"name": "Core", "children": [
                {"name": "XOR Pattern"},
                {"name": "Bit Masking"},
            ]},
            {"name": "Usage", "children": [
                {"name": "Subset via Bits"},
                {"name": "Bit Checks"},
                {"name": "Prefix XOR"},
            ]},
        ],
    },
    {
        "topic_id": "TOP-SORTING", "name": "Sorting Algorithms", "color": "#E2E8F0", "prereqs": ["TOP-ARRAY"],
        "children": [
            {"name": "Bubble Sort"},
            {"name": "Selection Sort"},
            {"name": "Insertion Sort"},
            {"name": "Merge Sort"},
            {"name": "Quick Sort"},
            {"name": "Heap Sort"},
            {"name": "Counting Sort"},
            {"name": "Radix Sort"},
            {"name": "Bucket Sort"},
        ],
    },
    {
        "topic_id": "TOP-RANGE", "name": "Range Structures", "color": "#059669", "prereqs": ["TOP-TREES", "TOP-ARRAY"],
        "children": [
            {"name": "Segment Tree", "children": [
                {"name": "Range Query"},
                {"name": "Lazy Propagation"},
            ]},
            {"name": "Fenwick Tree", "children": [
                {"name": "Prefix Query"},
            ]},
        ],
    },
]

def slug(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", text.upper()).strip("_")[:24]

topics = []
concepts = []
seen_ids = set()

def walk(topic_id: str, node: dict, parent_id: str | None, depth: int, order: int):
    base = f"CON-{topic_id.replace('TOP-', '')}-{slug(node['name'])}"
    cid = base
    n = 2
    while cid in seen_ids:
        cid = f"{base}_{n}"
        n += 1
    seen_ids.add(cid)

    children = node.get("children", [])
    concepts.append({
        "concept_id": cid,
        "topic_id": topic_id,
        "parent_concept_id": parent_id,
        "name": node["name"],
        "depth": depth,
        "display_order": order,
        "is_leaf": len(children) == 0,
        "prerequisite_ids": [parent_id] if parent_id else [],
        "status": "active",
    })
    for idx, child in enumerate(children, start=1):
        walk(topic_id, child, cid, depth + 1, idx)

for t_order, t in enumerate(RAW_TREE, start=1):
    topics.append({
        "topic_id": t["topic_id"],
        "name": t["name"],
        "color_hex": t["color"],
        "display_order": t_order,
        "prerequisite_topic_ids": t["prereqs"],
        "status": "active",
    })
    for c_order, child in enumerate(t["children"], start=1):
        walk(t["topic_id"], child, None, 1, c_order)

payload = {
    "schema_version": "2.0",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "topics": topics,
    "concepts": concepts,
}

OUT_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
leaves = sum(1 for c in concepts if c["is_leaf"])
print(f"SUCCESS: Wrote {OUT_FILE}")
print(f"Topics: {len(topics)} | Total Concept Nodes: {len(concepts)} | Leaf Sub-categories: {leaves}")