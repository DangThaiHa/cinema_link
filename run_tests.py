from pathlib import Path
import subprocess
import sys
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    base = Path(__file__).resolve().parent
    if not __debug__:
        raise SystemExit('Chạy Python không kèm -O để bật kiểm tra.')
    for script in ('verify_sources.py', 'check_identity.py', 'check_leiden.py', 'test_press.py', 'check_extended.py', 'check_profiles.py', 'check_chat_network.py', 'check_rank.py', 'compare_paths.py', 'score_reviews.py'):
        subprocess.run([sys.executable, '-X', 'utf8', '-m', 'tests.' + Path(script).stem], cwd=base, check=True)
    if args.live:
        from app import connect
        from tests.test_press import check
        cinema = connect(base/'models/Qwen3-4B-Q4_K_M.gguf')
        try:
            check(cinema)
            from tests import check_extended
            check_extended.check(cinema)
        finally:
            cinema.driver.close()
    print('Đã chạy xong. Xem riêng các mẫu khác nhãn và chưa đủ bằng chứng ở trên.')

if __name__ == '__main__':
    main()
