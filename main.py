from app.app import CyberMascotApp
import sys


def main():
    mascot = CyberMascotApp()
    try:
        sys.exit(mascot.run())
    except KeyboardInterrupt:
        print("\n[系统] Ctrl-C 捕获，执行干净关闭...")
        mascot.shutdown()


if __name__ == "__main__":
    main()
