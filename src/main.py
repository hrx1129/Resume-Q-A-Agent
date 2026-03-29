def main():
    from src.agent.rag_agent import my_agent

    print("简历问答 Agent 已启动，输入问题（输入 exit 退出）：")
    while True:
        q = input("\n请输入问题：")
        if q.lower() in ["exit", "quit"]:
            break
        ans = my_agent(q)
        print("\n最终回答：", ans)

if __name__ == "__main__":
    main()