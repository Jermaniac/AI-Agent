memory = {}

def get_memory(user):
    return memory.get(user, [])[-6:]

def add_memory(user, role, message):
    if user not in memory:
        memory[user] = []

    memory[user].append({
        "role": role,
        "content": message
    })
