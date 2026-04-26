"""
Windows AI Agent — FinTech Edition
CLI Entry Point with colored output and argument parsing.
"""
import argparse
import sys
import os

# Enable ANSI colors on Windows
if sys.platform == "win32":
    os.system("")  # enables VT100 escape sequences on Windows 10+

from config import (
    Colors, OLLAMA_MODEL,
    print_banner, print_divider, print_success, print_error,
    print_info, print_warning, print_agent,
)
from agent.security import set_role, get_role
from agent.core import ask_agent, memory


def login_prompt() -> str:
    """Interactive role selection."""
    print(f"\n{Colors.CYAN}  Mevcut Roller:{Colors.RESET}")
    print(f"    {Colors.GREEN}1{Colors.RESET} — 👁️  Viewer  (salt okunur)")
    print(f"    {Colors.YELLOW}2{Colors.RESET} — 📊 Analyst (analiz + şifreleme)")
    print(f"    {Colors.RED}3{Colors.RESET} — 🔑 Admin   (tam yetki)")
    print()

    role_map = {'1': 'viewer', '2': 'analyst', '3': 'admin'}
    while True:
        choice = input(f"  Rolünüzü seçin (1/2/3): ").strip()
        if choice in role_map:
            return role_map[choice]
        print_error("Geçersiz seçim. Lütfen 1, 2 veya 3 girin.")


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
        '--version', action='version',
        version='Windows AI Agent v3.0 — FinTech Edition'
    )

    args = parser.parse_args()

    # Banner
    print_banner()

    # Role
    if args.role:
        set_role(args.role)
        print_success(f"Rol ayarlandı: {args.role.upper()}")
    else:
        role = login_prompt()
        set_role(role)

    role_emoji = {'viewer': '👁️', 'analyst': '📊', 'admin': '🔑'}
    current_role = get_role()
    print()
    print_success(f"Hoş geldiniz! Rol: {role_emoji.get(current_role, '')} {current_role.upper()}")
    print_info(f"Model: {OLLAMA_MODEL}")
    print_divider()
    print(f"  {Colors.DIM}Çıkmak için 'exit' veya 'quit' yazın.{Colors.RESET}")
    print(f"  {Colors.DIM}Hafızayı temizlemek için 'clear' yazın.{Colors.RESET}")
    print()

    # Main loop
    while True:
        try:
            user_input = input(f"  {Colors.GREEN}{Colors.BOLD}You ▸ {Colors.RESET}")

            if not user_input.strip():
                continue

            cmd = user_input.strip().lower()
            if cmd in ['exit', 'quit', 'q']:
                print()
                print_agent("Güle güle! 👋")
                break
            elif cmd == 'clear':
                memory.clear()
                print_success("Sohbet hafızası temizlendi.")
                continue
            elif cmd == 'help':
                print_info("Kullanılabilir komutlar:")
                print(f"    {Colors.CYAN}exit/quit{Colors.RESET}  — Çıkış")
                print(f"    {Colors.CYAN}clear{Colors.RESET}     — Sohbet hafızasını temizle")
                print(f"    {Colors.CYAN}help{Colors.RESET}      — Bu yardım mesajı")
                print()
                continue

            print()
            print_agent("Düşünüyorum...")
            print()
            final_reply = ask_agent(user_input)
            print()
            print_divider()
            print(f"  {Colors.MAGENTA}{Colors.BOLD}Agent ▸{Colors.RESET} {final_reply}")
            print_divider()
            print()

        except KeyboardInterrupt:
            print()
            print_agent("Güle güle! 👋")
            break
        except Exception as e:
            print_error(f"Beklenmeyen hata: {e}")


if __name__ == '__main__':
    main()
