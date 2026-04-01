import subprocess
import sys
import os

jarvis_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "jarvis.py"))
python_path = sys.executable

task_xml = f"""<?xml version="1.0"?>
<Task xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers><LogonTrigger><Enabled>true</Enabled></LogonTrigger></Triggers>
  <Actions>
    <Exec>
      <Command>{python_path}</Command>
      <Arguments>{jarvis_path}</Arguments>
      <WorkingDirectory>{os.path.dirname(jarvis_path)}</WorkingDirectory>
    </Exec>
  </Actions>
  <Settings><Hidden>true</Hidden></Settings>
</Task>"""

with open("jarvis_task.xml", "w") as f:
    f.write(task_xml)

subprocess.run(["schtasks", "/Create", "/TN", "JARVIS", "/XML", "jarvis_task.xml", "/F"])
os.remove("jarvis_task.xml")
print("JARVIS registered as a startup task.")
