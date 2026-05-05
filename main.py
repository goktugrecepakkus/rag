"""
Windows AI Agent - FinTech Edition
CLI Entry Point with colored output and argument parsing.
"""
import argparse
import sys
import os

# Enable ANSI colors on Windows
if sys.platform == "win32":
    os.system("")  # enables VT100 escape sequences on Windows 10+

from config import (
    Colors, OLLAMA_MODEL, TELEGRAM_TOKEN, TELEGRAM_ALLOWED_CHAT_ID,
    _safe_print, print_banner, print_divider, print_success, print_error,
    print_info, print_warning, print_agent,
)
from agent.security import set_role, get_role
from agent.core import ask_agent, memory


def login_prompt() -> str:
    """Interactive role selection."""
    _safe_print(f"\n{Colors.CYAN}  Mevcut Roller:{Colors.RESET}")
    _safe_print(f"    {Colors.GREEN}1{Colors.RESET} - Viewer  (salt okunur)")
    _safe_print(f"    {Colors.YELLOW}2{Colors.RESET} - Analyst (analiz + sifreleme)")
    _safe_print(f"    {Colors.RED}3{Colors.RESET} - Admin   (tam yetki)")
    print()

    role_map = {'1': 'viewer', '2': 'analyst', '3': 'admin'}
    while True:
        choice = input(f"  Rolunuzu secin (1/2/3): ").strip()
        if choice in role_map:
            return role_map[choice]
        print_error("Gecersiz secim. Lutfen 1, 2 veya 3 girin.")


def main():
    parser = argparse.ArgumentParser(
        description="Windows AI Agent - FinTech Edition",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Interactive start
  python main.py --role admin       # Start with admin role
  python main.py --role analyst --model llama3.2:3b
        """
    )
    parser.add_argument(
        '--role', choices=['viewer', 'analyst', 'admin'],
        help='Starting role (viewer/analyst/admin)'
    )
    parser.add_argument(
        '--model', default=None,
        help=f'Ollama model name (default: {OLLAMA_MODEL})'
    )
    parser.add_argument(
        '--mode', choices=['cli', 'telegram'], default='cli',
        help='Run mode: cli (default) or telegram bot'
    )
    parser.add_argument(
        '--version', action='version',
        version='Windows AI Agent v3.0 - FinTech Edition'
    )

    args = parser.parse_args()

    # ── Telegram mode ──────────────────────────────────────────────
    if args.mode == 'telegram':
        token    = TELEGRAM_TOKEN or (args.model and "")  # model arg unused here
        chat_id  = TELEGRAM_ALLOWED_CHAT_ID
        if not token or not chat_id:
            print_error("TELEGRAM_TOKEN ve TELEGRAM_ALLOWED_CHAT_ID .env dosyasinda tanimlanmali.")
            sys.exit(1)
        print_banner()
        print_info("Mod: Telegram Bot")
        from agent.telegram_bot import run_telegram_bot
        run_telegram_bot(token, chat_id)
        return

    # Banner
    print_banner()

    # Role
    if args.role:
        set_role(args.role)
        print_success(f"Rol ayarlandi: {args.role.upper()}")
    else:
        role = login_prompt()
        set_role(role)

    role_labels = {'viewer': '[Viewer]', 'analyst': '[Analyst]', 'admin': '[Admin]'}
    current_role = get_role()
    print()
    print_success(f"Hos geldiniz! Rol: {role_labels.get(current_role, '')} {current_role.upper()}")
    print_info(f"Model: {OLLAMA_MODEL} (Multi-Agent Orchestrator Aktif)")
    print_info(f"GUI Failsafe: Aktif (Fareyi sol ust koseye goturerek durdurabilirsiniz)")
    print_divider()
    _safe_print(f"  {Colors.DIM}Cikmak icin 'exit' veya 'quit' yazin.{Colors.RESET}")
    _safe_print(f"  {Colors.DIM}Hafizayi temizlemek icin 'clear' yazin.{Colors.RESET}")
    print()

    # Main loop
    while True:
        try:
            user_input = input(f"  {Colors.GREEN}{Colors.BOLD}You > {Colors.RESET}")

            if not user_input.strip():
                continue

            cmd = user_input.strip().lower()
            if cmd in ['exit', 'quit', 'q']:
                print()
                print_agent("Gule gule!")
                break
            elif cmd == 'clear':
                memory.clear()
                print_success("Sohbet hafizasi temizlendi.")
                continue
            elif cmd == 'help':
                print_info("Kullanilabilir komutlar:")
                _safe_print(f"    {Colors.CYAN}exit/quit{Colors.RESET}  - Cikis")
                _safe_print(f"    {Colors.CYAN}clear{Colors.RESET}     - Sohbet hafizasini temizle")
                _safe_print(f"    {Colors.CYAN}help{Colors.RESET}      - Bu yardim mesaji")
                print()
                continue

            print()
            print_agent("Mülahaza Ediyorum...")
            print()
            final_reply = ask_agent(user_input)
            print()
            print_divider()
            _safe_print(f"  {Colors.MAGENTA}{Colors.BOLD}Agent >{Colors.RESET} {final_reply}")
            print_divider()
            print()

        except KeyboardInterrupt:
            print()
            print_agent("Gule gule!")
            break
        except Exception as e:
            print_error(f"Beklenmeyen hata: {e}")


if __name__ == '__main__':
    main()
