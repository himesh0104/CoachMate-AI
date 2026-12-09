import os
import glob
import re

model_files = glob.glob('backend/app/models/*.py')

for file in model_files:
    with open(file, 'r') as f:
        content = f.read()
    
    # Replace ForeignKey("users.id") with ForeignKey("User.id")
    content = content.replace('ForeignKey("users.id")', 'ForeignKey("User.id")')
    
    # Replace ForeignKey("games.id") with ForeignKey("Game.id")
    content = content.replace('ForeignKey("games.id")', 'ForeignKey("Game.id")')
    
    with open(file, 'w') as f:
        f.write(content)
