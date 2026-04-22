content = open('app.py').read()

# Count occurrences
count = content.count("def audit_log")
print(f"Found {count} audit_log definitions")

# Keep only first one, remove second
first = content.find("@app.route('/admin/audit-log')")
second = content.find("@app.route('/admin/audit-log')", first + 1)

if second > 0:
    end = content.find("\nif __name__", second)
    content = content[:second] + content[end:]
    open('app.py', 'w').write(content)
    print('Duplicate removed!')
else:
    print('No duplicate found')