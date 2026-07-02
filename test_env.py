import sys
sys.stdout.write("Hello from Python\n")
sys.stdout.flush()
print("Print works too")
import os
print("CWD:", os.getcwd())
print("data exists:", os.path.isdir("data"))
