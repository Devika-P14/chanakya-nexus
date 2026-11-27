import hashlib
import heapq
import os
import re
import time
import uuid
from collections import deque


# ==============================================================================
# 1. MULTI-ATTRIBUTE TRIE (PREFIX TREE) FOR LIVE AUTOCOMPLETE USER SEARCH
# ==============================================================================
class TrieNode:
    def __init__(self):
        self.children = {}          # char -> TrieNode
        self.usernames = set()      # matching usernames at this prefix


class UserTrie:
    """
    Prefix Tree supporting O(L) prefix search across:
    - Full name & name tokens
    - Username (@handle)
    - Programme (e.g., B.Tech CSAI, EECS, EVE)
    - Academic Year (e.g., 1st Year, 2nd Year, 3rd Year)
    - Technical Skills (e.g., Python, PyTorch, Verilog, Arduino)
    """

    def __init__(self):
        self.root = TrieNode()

    def insert(self, keyword, username):
        cleaned = keyword.lower().strip()
        if not cleaned:
            return
        node = self.root
        for char in cleaned:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]
            node.usernames.add(username)

    def search_prefix(self, prefix):
        cleaned = prefix.lower().strip()
        if not cleaned:
            return []
        node = self.root
        for char in cleaned:
            if char not in node.children:
                return []
            node = node.children[char]
        return list(node.usernames)


# ==============================================================================
# 2. N-ARY TREE NODE FOR NESTED COMMENTS & REPLIES (EXTRA CREDIT)
# ==============================================================================
class CommentNode:
    """Represents a comment or nested reply inside an N-ary tree."""

    def __init__(self, comment_id, author, text, timestamp=None, edited=False, replies=None):
        self.comment_id = comment_id
        self.author = author
        self.text = text
        self.timestamp = timestamp or time.time()
        self.edited = edited
        self.replies = replies if replies is not None else []

    def to_dict(self):
        return {
            "comment_id": self.comment_id,
            "author": self.author,
            "text": self.text,
            "timestamp": self.timestamp,
            "edited": self.edited,
            "replies": [r.to_dict() for r in self.replies],
        }


# ==============================================================================
# 3. CORE IN-MEMORY SOCIAL NETWORK ENGINE (V2.0)
# ==============================================================================
class ChanakyaNexusEngine:
    """
    Pure In-Memory Data Structures & Algorithms Engine:
    - Hash Table (dict): O(1) user, post & community lookup
    - Adjacency List (dict of sets): Undirected graph G(V, E) without self/multiple edges
    - Queues (deque): Pending connection requests (directed edges) & notifications
    - BFS: Degree of connection (1st, 2nd, 3rd) & shortest path chain
    - Jaccard Similarity: Ranked 'People You May Know'
    - Max-Heap (heapq): Chronological home feed & trending posts
    - Multi-Attribute Trie: Live O(L) prefix autocomplete by Name, Year, Skill & Programme
    - N-ary Tree: Nested comment & reply threads with edit support
    - Stack (list): Profile navigation history (Back button)
    """

    def __init__(self):
        self.users = {}                 # Hash Table: username -> user dict
        self.adj_list = {}              # Adjacency List: username -> set of connected usernames
        self.pending_requests = {}      # Queue per receiver: username -> deque([sender1, ...])
        self.notifications = {}         # Queue per user: username -> deque([notif_dict, ...])
        self.posts = {}                 # Hash Table: post_id -> post dict
        self.communities = {}           # Hash Table: community_id -> {id, name, description, members: set()}
        self.nav_stacks = {}            # Stack per user: username -> list of visited profiles
        self.trie = UserTrie()          # Multi-attribute Prefix Trie

    # --------------------------------------------------------------------------
    # REAL-WORLD PASSWORD POLICY & SALTED PBKDF2-SHA256 HASHING
    # --------------------------------------------------------------------------
    @staticmethod
    def validate_password_strength(password):
        if len(password) < 8:
            return False, "Password must be at least 8 characters long."
        if not re.search(r"[A-Z]", password):
            return False, "Password must include at least one uppercase letter (A-Z)."
        if not re.search(r"[a-z]", password):
            return False, "Password must include at least one lowercase letter (a-z)."
        if not re.search(r"\d", password):
            return False, "Password must include at least one number (0-9)."
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=\[\]\\;/`~]", password):
            return False, "Password must include at least one special character (e.g., @, #, $, !)."
        return True, "Strong password verified."

    @staticmethod
    def hash_password(raw_password, salt_hex=None):
        salt = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
        dk = hashlib.pbkdf2_hmac("sha256", raw_password.encode("utf-8"), salt, 100_000)
        return f"{salt.hex()}:{dk.hex()}"

    @classmethod
    def verify_password(cls, raw_password, stored_hash):
        try:
            salt_hex, _ = stored_hash.split(":")
            return cls.hash_password(raw_password, salt_hex) == stored_hash
        except ValueError:
            return False

    def _rebuild_trie(self):
        """
        Indexes every user across Name, Username, Programme, Academic Year, and Skills
        so prefix search resolves any attribute in O(L) time.
        """
        self.trie = UserTrie()
        for user in self.users.values():
            uname = user["username"]
            # 1. Username & @username
            self.trie.insert(uname, uname)
            self.trie.insert(f"@{uname}", uname)

            # 2. Full name & individual name tokens
            self.trie.insert(user["name"], uname)
            for part in user["name"].split():
                self.trie.insert(part, uname)

            # 3. Programme full string & tokens (e.g., "B.Tech CSAI" -> "b.tech", "csai")
            prog = user.get("programme", "")
            self.trie.insert(prog, uname)
            for token in re.split(r"[\s/()-]+", prog):
                if token:
                    self.trie.insert(token, uname)

            # 4. Year full string & tokens (e.g., "2nd Year" -> "2nd", "year", "2")
            yr = user.get("year", "")
            self.trie.insert(yr, uname)
            for token in yr.split():
                self.trie.insert(token, uname)
            digits = re.findall(r"\d+", yr)
            for d in digits:
                self.trie.insert(d, uname)

            # 5. Each technical skill & multi-word skill tokens
            for skill in user.get("skills", []):
                self.trie.insert(skill, uname)
                for token in skill.split():
                    self.trie.insert(token, uname)

    def _push_notification(self, target_user, message, category="info"):
        if target_user not in self.notifications:
            self.notifications[target_user] = deque(maxlen=30)
        self.notifications[target_user].appendleft({
            "id": str(uuid.uuid4())[:8],
            "message": message,
            "category": category,
            "time": time.strftime("%I:%M %p"),
        })

    # --------------------------------------------------------------------------
    # PART 1: ACCOUNTS, PROFILES, SKILL UPGRADES & EDITING
    # --------------------------------------------------------------------------
    def signup(self, username, password, name, programme, year, bio, skills):
        username = username.strip().lower()
        if not username or not password or not name:
            return False, "Username, password, and full name are required."
        if not re.match(r"^[a-z0-9_]{3,20}$", username):
            return False, "Username must be 3-20 characters (lowercase letters, numbers, underscores)."
        if username in self.users:
            return False, "Username already exists. Choose a unique handle."

        strong, msg = self.validate_password_strength(password)
        if not strong:
            return False, msg

        skill_list = [s.strip() for s in skills.split(",") if s.strip()] if isinstance(skills, str) else skills

        self.users[username] = {
            "username": username,
            "password_hash": self.hash_password(password),
            "name": name.strip(),
            "programme": programme.strip() or "B.Tech CSAI",
            "year": str(year).strip() or "2nd Year",
            "bio": bio.strip() or "Student at Chanakya University",
            "skills": skill_list,
        }
        self.adj_list[username] = set()
        self.pending_requests[username] = deque()
        self.notifications[username] = deque(maxlen=30)
        self.nav_stacks[username] = []
        self._rebuild_trie()
        return True, "Account created successfully!"

    def login(self, username, password):
        username = username.strip().lower()
        user = self.users.get(username)
        if not user:
            return False, "User not found."
        if not self.verify_password(password, user["password_hash"]):
            return False, "Incorrect password."
        return True, "Logged in!"

    def update_profile(self, username, name, programme, year, bio, skills):
        if username not in self.users or not name.strip():
            return False, "Invalid profile details."
        skill_list = [s.strip() for s in skills.split(",") if s.strip()] if isinstance(skills, str) else skills
        self.users[username].update({
            "name": name.strip(),
            "programme": programme.strip() or self.users[username]["programme"],
            "year": str(year).strip() or self.users[username]["year"],
            "bio": bio.strip(),
            "skills": skill_list,
        })
        self._rebuild_trie()
        return True, "Profile updated and multi-attribute Trie refreshed!"

    def add_skill(self, username, new_skill):
        if username not in self.users:
            return False, "User not found."
        cleaned = new_skill.strip()
        if not cleaned:
            return False, "Skill name cannot be empty."
        existing_lower = {s.lower() for s in self.users[username]["skills"]}
        if cleaned.lower() in existing_lower:
            return False, f"'{cleaned}' is already listed in your skills."
        self.users[username]["skills"].append(cleaned)
        self._rebuild_trie()
        return True, f"Added skill '{cleaned}' and indexed it in Trie search!"

    def remove_skill(self, username, skill_to_remove):
        if username not in self.users:
            return False
        self.users[username]["skills"] = [
            s for s in self.users[username]["skills"] if s.lower() != skill_to_remove.lower()
        ]
        self._rebuild_trie()
        return True

    def change_password(self, username, current_pw, new_pw):
        user = self.users.get(username)
        if not user:
            return False, "User not found."
        if not self.verify_password(current_pw, user["password_hash"]):
            return False, "Current password is incorrect."
        strong, msg = self.validate_password_strength(new_pw)
        if not strong:
            return False, msg
        user["password_hash"] = self.hash_password(new_pw)
        return True, "Password updated securely!"

    # --------------------------------------------------------------------------
    # STACK: PROFILE NAVIGATION HISTORY (BACK BUTTON)
    # --------------------------------------------------------------------------
    def record_profile_visit(self, viewer, target):
        if viewer == target or viewer not in self.users:
            return
        stack = self.nav_stacks.setdefault(viewer, [])
        if not stack or stack[-1] != target:
            stack.append(target)

    def pop_previous_profile(self, viewer):
        stack = self.nav_stacks.get(viewer, [])
        if len(stack) >= 2:
            stack.pop()
            return stack[-1]
        elif len(stack) == 1:
            return stack.pop()
        return None

    # --------------------------------------------------------------------------
    # PART 2: CONNECTIONS, GRAPH ALGORITHMS (BFS & JACCARD SIMILARITY)
    # --------------------------------------------------------------------------
    def send_request(self, sender, receiver):
        if sender == receiver:
            return False, "Cannot connect with yourself (no self-edges allowed)."
        if receiver not in self.users:
            return False, "Target student does not exist."
        if receiver in self.adj_list[sender]:
            return False, "You are already connected (no duplicate edges)."
        if sender in self.pending_requests[receiver]:
            return False, "Connection request already pending."
        if receiver in self.pending_requests[sender]:
            return self.accept_request(sender, receiver)

        self.pending_requests[receiver].append(sender)
        self._push_notification(
            receiver,
            f"{self.users[sender]['name']} (@{sender}) sent you a connection request.",
            "request",
        )
        return True, f"Connection request sent to @{receiver}."

    def accept_request(self, receiver, sender):
        queue = self.pending_requests.get(receiver, deque())
        if sender not in queue:
            return False, "No pending request from this user."
        queue.remove(sender)
        self.adj_list[receiver].add(sender)
        self.adj_list[sender].add(receiver)
        self._push_notification(
            sender,
            f"{self.users[receiver]['name']} (@{receiver}) accepted your connection request!",
            "accept",
        )
        return True, f"Connected with @{sender}!"

    def reject_request(self, receiver, sender):
        queue = self.pending_requests.get(receiver, deque())
        if sender in queue:
            queue.remove(sender)
            return True, f"Rejected request from @{sender}."
        return False, "Request not found."

    def cancel_request(self, sender, receiver):
        queue = self.pending_requests.get(receiver, deque())
        if sender in queue:
            queue.remove(sender)
            return True, f"Cancelled request to @{receiver}."
        return False, "No outgoing request found."

    def remove_connection(self, user_a, user_b):
        if user_b in self.adj_list.get(user_a, set()):
            self.adj_list[user_a].remove(user_b)
            self.adj_list[user_b].remove(user_a)
            return True, f"Removed connection with @{user_b}."
        return False, "Not connected."

    def get_sent_requests(self, sender):
        return [recv for recv, q in self.pending_requests.items() if sender in q]

    def get_mutual_connections(self, user_a, user_b):
        if user_a not in self.adj_list or user_b not in self.adj_list:
            return []
        return sorted(list(self.adj_list[user_a].intersection(self.adj_list[user_b])))

    def bfs_shortest_path(self, start, target):
        if start not in self.adj_list or target not in self.adj_list:
            return None, []
        if start == target:
            return 0, [start]

        visited = {start}
        queue = deque([(start, [start])])

        while queue:
            current, path = queue.popleft()
            for neighbor in self.adj_list[current]:
                if neighbor == target:
                    full_path = path + [neighbor]
                    return len(full_path) - 1, full_path
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))

        return None, []

    def recommend_people(self, username, limit=5):
        if username not in self.adj_list:
            return []

        my_friends = self.adj_list[username]
        my_skills = set(s.lower() for s in self.users[username]["skills"])
        sent_to = set(self.get_sent_requests(username))
        incoming_from = set(self.pending_requests.get(username, []))

        scored_candidates = []
        for candidate in self.users:
            if (
                candidate == username
                or candidate in my_friends
                or candidate in sent_to
                or candidate in incoming_from
            ):
                continue

            cand_friends = self.adj_list[candidate]
            union_size = len(my_friends.union(cand_friends))
            mutual_count = len(my_friends.intersection(cand_friends))
            jaccard = (mutual_count / union_size) if union_size > 0 else 0.0

            cand_skills = set(s.lower() for s in self.users[candidate]["skills"])
            shared_skills = len(my_skills.intersection(cand_skills))
            same_prog = 1 if self.users[candidate]["programme"] == self.users[username]["programme"] else 0

            total_score = round(jaccard * 100 + shared_skills * 5 + same_prog * 2, 2)
            scored_candidates.append({
                "user": self.users[candidate],
                "jaccard": round(jaccard, 3),
                "mutual_count": mutual_count,
                "shared_skills": shared_skills,
                "score": total_score,
            })

        scored_candidates.sort(key=lambda x: x["score"], reverse=True)
        return scored_candidates[:limit]

    # --------------------------------------------------------------------------
    # PART 3 & EXTRA CREDITS: POSTS, EDITING, MAX-HEAP FEED, N-ARY COMMENTS
    # --------------------------------------------------------------------------
    def create_post(self, author, title, content, image_data="", community_id=""):
        if author not in self.users or not content.strip():
            return None
        post_id = str(uuid.uuid4())[:8]
        self.posts[post_id] = {
            "post_id": post_id,
            "author": author,
            "title": title.strip() or "Project / Tech Idea",
            "content": content.strip(),
            "image_data": image_data.strip(),
            "community_id": community_id.strip(),
            "timestamp": time.time(),
            "created_str": time.strftime("%b %d, %I:%M %p"),
            "edited": False,
            "likes": [],
            "comments": [],
        }
        return post_id

    def edit_post(self, username, post_id, new_title, new_content, new_community_id=""):
        post = self.posts.get(post_id)
        if not post or post["author"] != username or not new_content.strip():
            return False
        post["title"] = new_title.strip() or post["title"]
        post["content"] = new_content.strip()
        post["community_id"] = new_community_id.strip()
        post["edited"] = True
        return True

    def delete_post(self, username, post_id):
        post = self.posts.get(post_id)
        if post and post["author"] == username:
            del self.posts[post_id]
            return True
        return False

    def toggle_like(self, username, post_id):
        post = self.posts.get(post_id)
        if not post:
            return False
        like_set = set(post["likes"])
        if username in like_set:
            like_set.remove(username)
        else:
            like_set.add(username)
            if post["author"] != username:
                self._push_notification(
                    post["author"],
                    f"{self.users[username]['name']} liked your post '{post['title']}'.",
                    "like",
                )
        post["likes"] = list(like_set)
        return True

    def add_comment(self, username, post_id, text, parent_comment_id=None):
        post = self.posts.get(post_id)
        if not post or not text.strip():
            return False

        new_node = CommentNode(
            comment_id=str(uuid.uuid4())[:8],
            author=username,
            text=text.strip(),
        )

        if not parent_comment_id:
            post["comments"].append(new_node.to_dict())
            if post["author"] != username:
                self._push_notification(
                    post["author"],
                    f"{self.users[username]['name']} commented on '{post['title']}'.",
                    "comment",
                )
            return True

        def insert_reply(comment_dicts):
            for c in comment_dicts:
                if c["comment_id"] == parent_comment_id:
                    c.setdefault("replies", []).append(new_node.to_dict())
                    if c["author"] != username:
                        self._push_notification(
                            c["author"],
                            f"{self.users[username]['name']} replied to your comment.",
                            "reply",
                        )
                    return True
                if insert_reply(c.get("replies", [])):
                    return True
            return False

        return insert_reply(post["comments"])

    def edit_comment(self, username, post_id, comment_id, new_text):
        post = self.posts.get(post_id)
        if not post or not new_text.strip():
            return False

        def dfs_edit(nodes):
            for node in nodes:
                if node["comment_id"] == comment_id and node["author"] == username:
                    node["text"] = new_text.strip()
                    node["edited"] = True
                    return True
                if dfs_edit(node.get("replies", [])):
                    return True
            return False

        return dfs_edit(post["comments"])

    def _count_comments(self, comment_dicts):
        total = 0
        for c in comment_dicts:
            total += 1 + self._count_comments(c.get("replies", []))
        return total

    def get_home_feed(self, username, community_filter=""):
        allowed_authors = set(self.adj_list.get(username, set()))
        allowed_authors.add(username)

        max_heap = []
        for post_id, post in self.posts.items():
            if post["author"] in allowed_authors:
                if community_filter and post.get("community_id") != community_filter:
                    continue
                heapq.heappush(max_heap, (-post["timestamp"], post_id))

        feed = []
        while max_heap:
            _, pid = heapq.heappop(max_heap)
            p = dict(self.posts[pid])
            p["author_obj"] = self.users[p["author"]]
            p["comment_count"] = self._count_comments(p["comments"])
            feed.append(p)
        return feed

    def get_trending_posts(self, limit=3):
        heap = []
        for pid, post in self.posts.items():
            c_count = self._count_comments(post["comments"])
            score = len(post["likes"]) * 2 + c_count * 3
            if score > 0:
                heapq.heappush(heap, (-score, -post["timestamp"], pid))

        trending = []
        while heap and len(trending) < limit:
            neg_score, _, pid = heapq.heappop(heap)
            p = dict(self.posts[pid])
            p["author_obj"] = self.users[p["author"]]
            p["score"] = -neg_score
            p["comment_count"] = self._count_comments(p["comments"])
            trending.append(p)
        return trending

    # --------------------------------------------------------------------------
    # PART 4: MULTI-ATTRIBUTE TRIE PREFIX SEARCH
    # --------------------------------------------------------------------------
    def search_users(self, query):
        if not query or not query.strip():
            return []
        matched_usernames = self.trie.search_prefix(query)
        return [self.users[u] for u in sorted(matched_usernames) if u in self.users]

    # --------------------------------------------------------------------------
    # EXTRA CREDIT 5: STUDENT COMMUNITIES (CREATE & JOIN/LEAVE)
    # --------------------------------------------------------------------------
    def create_community(self, cid, name, description, creator):
        name = name.strip()
        if not name:
            return False, "Community name is required."
        if not cid:
            base_slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:18]
            cid = f"{base_slug}_{str(uuid.uuid4())[:4]}"
        if cid in self.communities:
            return False, "Community ID already exists."
        self.communities[cid] = {
            "id": cid,
            "name": name,
            "description": description.strip() or f"Student group led by @{creator}",
            "members": {creator},
        }
        return True, f"Community '{name}' created!"

    def toggle_community_membership(self, username, cid):
        comm = self.communities.get(cid)
        if not comm:
            return False
        if username in comm["members"]:
            comm["members"].remove(username)
        else:
            comm["members"].add(username)
        return True

    # --------------------------------------------------------------------------
    # JSON SERIALIZATION
    # --------------------------------------------------------------------------
    def export_state(self):
        return {
            "users": self.users,
            "adj_list": {u: list(neighbors) for u, neighbors in self.adj_list.items()},
            "pending_requests": {u: list(q) for u, q in self.pending_requests.items()},
            "notifications": {u: list(q) for u, q in self.notifications.items()},
            "posts": self.posts,
            "communities": {
                cid: {
                    "id": c["id"],
                    "name": c["name"],
                    "description": c["description"],
                    "members": list(c["members"]),
                }
                for cid, c in self.communities.items()
            },
        }

    def import_state(self, data):
        self.users = data.get("users", {})
        self.adj_list = {u: set(n) for u, n in data.get("adj_list", {}).items()}
        self.pending_requests = {u: deque(q) for u, q in data.get("pending_requests", {}).items()}
        self.notifications = {u: deque(q, maxlen=30) for u, q in data.get("notifications", {}).items()}
        self.posts = data.get("posts", {})
        self.communities = {
            cid: {
                "id": c["id"],
                "name": c["name"],
                "description": c["description"],
                "members": set(c["members"]),
            }
            for cid, c in data.get("communities", {}).items()
        }
        self.nav_stacks = {u: [] for u in self.users}
        self._rebuild_trie()