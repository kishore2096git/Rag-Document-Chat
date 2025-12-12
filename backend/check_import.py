try:
    from langchain.callbacks.manager import CallbackManagerForLLMRun
    print("Found in: langchain.callbacks.manager")
except ImportError:
    print("Not found in: langchain.callbacks.manager")

try:
    from langchain_core.callbacks.manager import CallbackManagerForLLMRun
    print("Found in: langchain_core.callbacks.manager")
except ImportError:
    print("Not found in: langchain_core.callbacks.manager")

try:
    from langchain_core.callbacks import CallbackManagerForLLMRun
    print("Found in: langchain_core.callbacks")
except ImportError:
    print("Not found in: langchain_core.callbacks")
