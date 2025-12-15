try:
    from langchain_classic.chains import ConversationalRetrievalChain
    print("Found ConversationalRetrievalChain in langchain_classic.chains")
except ImportError:
    print("Not found ConversationalRetrievalChain in langchain_classic.chains")

try:
    from langchain.chains import ConversationalRetrievalChain
    print("Found ConversationalRetrievalChain in langchain.chains")
except ImportError:
    print("Not found ConversationalRetrievalChain in langchain.chains")
