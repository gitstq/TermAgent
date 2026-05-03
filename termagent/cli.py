"""
CLI入口模块

提供TermAgent的命令行接口，包括交互式REPL和单次执行模式。
"""

import argparse
import sys
from typing import List, Optional

from . import __version__
from .agent import Agent
from .config import Config
from .ui.renderer import Renderer
from .ui.theme import get_theme


def build_parser() -> argparse.ArgumentParser:
    """构建命令行参数解析器。"""
    parser = argparse.ArgumentParser(
        prog="termagent",
        description="TermAgent - 轻量级终端AI编码代理CLI工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  termagent                        # 启动交互式REPL\n"
            "  termagent -p deepseek -m deepseek-chat  # 指定提供者和模型\n"
            "  termagent -e \"解释这段代码\"         # 单次执行\n"
            "  termagent --list-providers         # 列出所有提供者\n"
            "  termagent --list-sessions          # 列出所有会话\n"
        ),
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"TermAgent {__version__}",
    )
    parser.add_argument(
        "-p", "--provider",
        type=str,
        default=None,
        help="LLM提供者 (openai/deepseek/claude/gemini)",
    )
    parser.add_argument(
        "-m", "--model",
        type=str,
        default=None,
        help="模型名称",
    )
    parser.add_argument(
        "-e", "--execute",
        type=str,
        default=None,
        help="单次执行模式，执行后退出",
    )
    parser.add_argument(
        "--no-stream",
        action="store_true",
        help="禁用流式输出",
    )
    parser.add_argument(
        "--theme",
        type=str,
        choices=["dark", "light"],
        default=None,
        help="终端主题",
    )
    parser.add_argument(
        "--list-providers",
        action="store_true",
        help="列出所有可用的LLM提供者",
    )
    parser.add_argument(
        "--list-sessions",
        action="store_true",
        help="列出所有已保存的会话",
    )
    parser.add_argument(
        "--load",
        type=str,
        default=None,
        metavar="NAME",
        help="加载指定会话",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="自定义配置文件路径",
    )
    return parser


def list_providers(config: Config, renderer: Renderer) -> None:
    """列出所有可用的LLM提供者。"""
    providers = config.get_provider_names()
    t = renderer.theme
    print(f"\n{t.bold(t.colored('可用提供者:', t.primary))}\n")
    for name in providers:
        provider = config.get_provider(name)
        if provider:
            api_key = provider.get("api_key", "")
            status = t.colored("已配置", t.success) if api_key else t.colored("未配置", t.error)
            models = provider.get("models", [])
            print(f"  {t.bold(t.colored(name, t.secondary))}  {status}")
            base_url = provider.get("base_url", "")
            print(f"    {t.dim('URL: ' + base_url)}")
            model_str = ", ".join(models[:3])
            print(f"    {t.dim('模型: ' + model_str)}")
            if len(models) > 3:
                print(f"    {t.dim(f'... (+{len(models) - 3} 个模型)')}")
            print()
    sys.exit(0)


def list_sessions(renderer: Renderer) -> None:
    """列出所有已保存的会话。"""
    from .session import Session
    sessions = Session.list_sessions()
    print(renderer.render_sessions_list(sessions))
    sys.exit(0)


def start_repl(agent: Agent, renderer: Renderer, use_stream: bool = True) -> None:
    """启动交互式REPL。

    Args:
        agent: Agent实例
        renderer: Renderer实例
        use_stream: 是否使用流式输出
    """
    # 显示欢迎信息
    print(renderer.render_welcome())

    while True:
        try:
            # 显示提示符并获取输入
            prompt = renderer.render_prompt(
                provider=agent.current_provider,
                model=agent.current_model,
            )
            print(prompt, end="", flush=True)

            # 多行输入模式：空行结束
            lines = []
            first_line = input()
            lines.append(first_line)

            # 如果是命令，直接处理
            if first_line.startswith("/"):
                command = first_line.strip()
                if not _handle_command(command, agent, renderer):
                    break  # 退出命令
                continue

            # 多行输入：继续读取直到空行
            while True:
                try:
                    line = input()
                    if line.strip() == "":
                        break
                    lines.append(line)
                except EOFError:
                    break

            user_message = "\n".join(lines).strip()
            if not user_message:
                continue

            # 显示用户消息
            print(renderer.render_user_message(user_message))

            # 显示助手回复头部
            print(renderer.render_assistant_header())

            # 获取AI回复
            if use_stream:
                for chunk in agent.chat_stream(user_message):
                    # 使用渲染器处理流式输出
                    rendered = renderer.stream_chunk(chunk)
                    if rendered:
                        print(rendered, end="", flush=True)
                # 刷新缓冲区
                remaining = renderer.flush_stream()
                if remaining:
                    print(remaining, end="", flush=True)
            else:
                response = agent.chat(user_message)
                print(renderer.render_markdown(response))

            print()  # 回复后空行

        except KeyboardInterrupt:
            print("\n")
            continue
        except EOFError:
            print("\n再见!")
            break


def _handle_command(command: str, agent: Agent, renderer: Renderer) -> bool:
    """处理REPL命令。

    Args:
        command: 命令字符串
        agent: Agent实例
        renderer: Renderer实例

    Returns:
        True继续运行，False退出
    """
    cmd = command.strip().lower()
    parts = command.strip().split(maxsplit=1)
    cmd_name = parts[0].lower()
    cmd_arg = parts[1] if len(parts) > 1 else ""

    if cmd_name in ("/exit", "/quit"):
        print(renderer.render_info("再见!"))
        return False

    elif cmd_name == "/help":
        print(renderer.render_help())

    elif cmd_name == "/clear":
        agent.clear_session()
        print(renderer.render_success("会话已清空。"))

    elif cmd_name == "/model":
        if not cmd_arg:
            print(renderer.render_info(
                f"当前模型: {agent.current_provider}/{agent.current_model}"
            ))
            models = agent.registry.get_models(agent.current_provider)
            if models:
                print(renderer.render_info(f"可用模型: {', '.join(models)}"))
        else:
            if agent.switch_model(cmd_arg):
                print(renderer.render_success(f"模型已切换为: {cmd_arg}"))
            else:
                print(renderer.render_error(f"切换模型失败: {cmd_arg}"))

    elif cmd_name == "/provider":
        if not cmd_arg:
            providers = agent.registry.get_provider_names()
            print(renderer.render_info(
                f"当前提供者: {agent.current_provider}\n"
                f"可用提供者: {', '.join(providers)}"
            ))
        else:
            if agent.switch_provider(cmd_arg):
                print(renderer.render_success(
                    f"提供者已切换为: {cmd_arg}/{agent.current_model}"
                ))
            else:
                print(renderer.render_error(f"未知提供者: {cmd_arg}"))

    elif cmd_name == "/save":
        name = cmd_arg.strip() if cmd_arg else None
        path = agent.save_session(name)
        print(renderer.render_success(f"会话已保存到: {path}"))

    elif cmd_name == "/load":
        if not cmd_arg:
            from .session import Session
            sessions = Session.list_sessions()
            print(renderer.render_sessions_list(sessions))
        else:
            if agent.load_session(cmd_arg.strip()):
                print(renderer.render_success(f"会话已加载: {cmd_arg.strip()}"))
            else:
                print(renderer.render_error(f"加载会话失败: {cmd_arg.strip()}"))

    elif cmd_name == "/sessions":
        from .session import Session
        sessions = Session.list_sessions()
        print(renderer.render_sessions_list(sessions))

    elif cmd_name == "/config":
        print(renderer.render_config(agent.config))

    elif cmd_name == "/theme":
        if not cmd_arg:
            print(renderer.render_info(f"当前主题: {agent.config.get('theme', 'dark')}"))
        elif cmd_arg.strip() in ("dark", "light"):
            agent.config.set("theme", cmd_arg.strip())
            renderer.theme = get_theme(cmd_arg.strip())
            print(renderer.render_success(f"主题已切换为: {cmd_arg.strip()}"))
        else:
            print(renderer.render_error("无效主题，可选: dark, light"))

    elif cmd_name == "/tokens":
        stats = agent.get_token_stats()
        print(renderer.render_info(
            f"Token使用统计: {stats.get('total_tokens', 0)} tokens"
        ))

    elif cmd_name == "/compact":
        """压缩会话历史，保留系统提示和最近的消息。"""
        messages = agent.session.messages
        if len(messages) <= 4:
            print(renderer.render_info("会话消息较少，无需压缩。"))
        else:
            # 保留系统提示和最近4条消息
            system_msgs = [m for m in messages if m["role"] == "system"]
            recent = messages[-4:]
            agent.session.messages = system_msgs + recent
            print(renderer.render_success(
                f"会话已压缩: {len(messages)} -> {len(agent.session.messages)} 条消息"
            ))

    else:
        print(renderer.render_error(f"未知命令: {cmd_name}。输入 /help 查看帮助。"))

    return True


def main(argv: Optional[List[str]] = None) -> None:
    """TermAgent CLI主入口。

    Args:
        argv: 命令行参数，默认使用sys.argv
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # 初始化配置
    config = Config(args.config)

    # 命令行参数覆盖配置
    if args.provider:
        config.set("default_provider", args.provider)
    if args.model:
        config.set("default_model", args.model)
    if args.no_stream:
        config.set("stream", False)
    if args.theme:
        config.set("theme", args.theme)

    # 确保目录存在
    config.ensure_dirs()

    # 初始化渲染器
    theme = get_theme(config.get("theme", "dark"))
    renderer = Renderer(theme)

    # 列出提供者
    if args.list_providers:
        list_providers(config, renderer)

    # 列出会话
    if args.list_sessions:
        list_sessions(renderer)

    # 初始化Agent
    agent = Agent(config=config, renderer=renderer)

    # 加载会话
    if args.load:
        if not agent.load_session(args.load):
            print(renderer.render_error(f"加载会话失败: {args.load}"))
            sys.exit(1)

    # 单次执行模式
    if args.execute:
        print(renderer.render_user_message(args.execute))
        print(renderer.render_assistant_header())
        use_stream = config.get("stream", True)
        if use_stream:
            for chunk in agent.chat_stream(args.execute):
                rendered = renderer.stream_chunk(chunk)
                if rendered:
                    print(rendered, end="", flush=True)
            remaining = renderer.flush_stream()
            if remaining:
                print(remaining, end="", flush=True)
        else:
            response = agent.chat(args.execute)
            print(renderer.render_markdown(response))
        print()
        sys.exit(0)

    # 启动交互式REPL
    use_stream = config.get("stream", True)
    start_repl(agent, renderer, use_stream)


if __name__ == "__main__":
    main()
