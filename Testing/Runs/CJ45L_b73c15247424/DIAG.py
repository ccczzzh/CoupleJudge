import sys, json
assert sys.flags.isolated == 1 and sys.dont_write_bytecode and 'artifact_tool' not in sys.modules
print(json.dumps({'python': sys.version.split()[0], 'isolated': sys.flags.isolated}))
