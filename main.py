# ================================
# 필요 라이브러리 설치 명령어
# pip install pyserial matplotlib pandas
# ================================

import serial
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import pandas as pd
from datetime import datetime
import threading
import time

# ================================
# 설정값 (본인 환경에 맞게 수정)
# ================================
PORT = 'COM3'          # Windows: 'COM3' / Mac: '/dev/ttyUSB0'
BAUD_RATE = 9600
SAFE_THRESHOLD = 300   # 안전 기준 (ppm)
WARN_THRESHOLD = 600   # 위험 기준 (ppm)

# ================================
# 전역 변수
# ================================
time_data = []
ppm_data = []
log_data = []

# ================================
# 시리얼 데이터 읽기
# ================================
def read_serial(ser):
    while True:
        try:
            line = ser.readline().decode('utf-8').strip()
            if line:
                ppm = float(line)
                current_time = datetime.now().strftime('%H:%M:%S')

                if ppm < SAFE_THRESHOLD:
                    status = "안전"
                elif ppm < WARN_THRESHOLD:
                    status = "주의"
                else:
                    status = "위험"

                time_data.append(current_time)
                ppm_data.append(ppm)
                log_data.append([current_time, ppm, status])

                # 최근 60개 데이터만 유지
                if len(time_data) > 60:
                    time_data.pop(0)
                    ppm_data.pop(0)

                print(f"[{current_time}] PPM: {ppm:.1f} | 상태: {status}")

        except ValueError:
            pass
        except Exception as e:
            print(f"오류 발생: {e}")

# ================================
# CSV 자동 저장 (10초마다)
# ================================
def save_csv():
    while True:
        if log_data:
            df = pd.DataFrame(log_data, columns=['시간', 'PPM', '상태'])
            df.to_csv('gas_log.csv', index=False, encoding='utf-8-sig')
            print("💾 gas_log.csv 저장 완료!")
        time.sleep(10)

# ================================
# 실시간 그래프
# ================================
def show_graph():
    fig, ax = plt.subplots(figsize=(12, 6))
    fig.patch.set_facecolor('#1a1a2e')

    def animate(frame):
        ax.clear()
        ax.set_facecolor('#16213e')

        if ppm_data:
            last_ppm = ppm_data[-1]

            # 농도에 따라 색상 변경
            if last_ppm < SAFE_THRESHOLD:
                color = '#00ff88'
                status = "✅ 안전"
            elif last_ppm < WARN_THRESHOLD:
                color = '#ffff00'
                status = "⚠️ 주의"
            else:
                color = '#ff4444'
                status = "🚨 위험"

            # 그래프 그리기
            ax.plot(range(len(ppm_data)), ppm_data,
                   color=color, linewidth=2, label='가스 농도')
            ax.fill_between(range(len(ppm_data)), ppm_data,
                          alpha=0.3, color=color)

            # 임계선
            ax.axhline(y=SAFE_THRESHOLD, color='yellow',
                      linestyle='--', alpha=0.7,
                      label=f'주의선 ({SAFE_THRESHOLD}ppm)')
            ax.axhline(y=WARN_THRESHOLD, color='red',
                      linestyle='--', alpha=0.7,
                      label=f'위험선 ({WARN_THRESHOLD}ppm)')

            # 현재 상태 텍스트
            ax.text(0.02, 0.95,
                   f'현재 농도: {last_ppm:.1f} ppm | {status}',
                   transform=ax.transAxes, fontsize=14,
                   color='white', verticalalignment='top',
                   bbox=dict(boxstyle='round',
                            facecolor='black', alpha=0.5))

        # 그래프 스타일
        ax.set_title('🔬 실시간 가스 농도 모니터링',
                    color='white', fontsize=16)
        ax.set_xlabel('시간 (초)', color='white')
        ax.set_ylabel('농도 (ppm)', color='white')
        ax.tick_params(colors='white')
        ax.legend(facecolor='#1a1a2e', labelcolor='white')
        ax.set_ylim(0, 1100)

        for spine in ax.spines.values():
            spine.set_edgecolor('white')

    ani = animation.FuncAnimation(fig, animate, interval=1000)
    plt.tight_layout()
    plt.show()

# ================================
# 메인 실행
# ================================
if __name__ == "__main__":
    print("=" * 50)
    print("  🔬 가스 모니터링 시스템 시작")
    print("=" * 50)

    try:
        ser = serial.Serial(PORT, BAUD_RATE, timeout=1)
        print(f"✅ 아두이노 연결 성공: {PORT}")

        # 시리얼 읽기 스레드
        t1 = threading.Thread(target=read_serial, args=(ser,))
        t1.daemon = True
        t1.start()

        # CSV 저장 스레드
        t2 = threading.Thread(target=save_csv)
        t2.daemon = True
        t2.start()

        # 실시간 그래프 실행
        show_graph()

    except serial.SerialException:
        print(f"❌ {PORT} 연결 실패!")
        print("👉 아두이노 연결 및 포트 번호를 확인하세요.")
    except KeyboardInterrupt:
        print("\n🛑 프로그램 종료")
