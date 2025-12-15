try:
    from langchain.chains import create_history_aware_retriever
    print("Found create_history_aware_retriever in langchain.chains")
except ImportError:
    print("Not found create_history_aware_retriever in langchain.chains")

try:
    from langchain.chains import create_retrieval_chain
    print("Found create_retrieval_chain in langchain.chains")
except ImportError:
    print("Not found create_retrieval_chain in langchain.chains")

try:
    from langchain.chains.combine_documents import create_stuff_documents_chain
    print("Found create_stuff_documents_chain in langchain.chains.combine_documents")
except ImportError:
    print("Not found create_stuff_documents_chain in langchain.chains.combine_documents")
