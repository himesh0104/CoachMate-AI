import re

with open('backend/migrations/versions/f8111835fa4a_unify_schemas.py', 'r') as f:
    content = f.read()

# Remove all alter_column blocks
content = re.sub(r"    op\.alter_column\([^)]+\)\n", "", content)

with open('backend/migrations/versions/f8111835fa4a_unify_schemas.py', 'w') as f:
    f.write(content)
