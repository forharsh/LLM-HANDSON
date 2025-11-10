from langchain_openai import ChatOpenAI
from langchain.chains.conversation.base import ConversationChain
from langchain.memory import ConversationSummaryBufferMemory

memory = ConversationSummaryBufferMemory(llm=llm, max_token_limit=200)


def add_contents_in_summary_memory(msg_list):
    print("Current memory contents:")

    memory.chat_memory.add_user_message("How do I cancel my order?")
    memory.chat_memory.add_ai_message("Your order is out for delivery and will reach you today.")
    memory.chat_memory.add_user_message("How do I cancel my order?")
    memory.chat_memory.add_ai_message("I can assist you here. What do you need help with?")

    for msg in memory.chat_memory.messages:
        print(f"{msg.type.upper()}: {msg.content}")

    return memory


# memory.chat_memory.add_user_message("How do I cancel my order?")
# memory.chat_memory.add_ai_message("Your order is out for delivery and will reach you today.")
# memory.chat_memory.add_user_message("How do I cancel my order?")
# memory.chat_memory.add_ai_message("I can assist you here. What do you need help with?")


summary_memory = add_contents_in_summary_memory()