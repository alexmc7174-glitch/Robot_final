"""
Emisor: webcam O video -> MediaPipe Pose (33) + Hands (21 por mano) -> One Euro -> UDP JSON.
Instalar: pip install -r requirements.txt
Ejecutar: python mocap_producer.py          (webcam en vivo, q para salir)
          python mocap_producer_video.py    (imitar video_demostrativo_mocap.mp4)

Schemas:
  pose_v2 (por defecto): pose_v1 + "left_hand" / "right_hand" (21 puntos o null)
  pose_v1: solo los 33 landmarks del cuerpo (el receptor tambien lo acepta)
"""
import cv2, json, math, socket, time
import mediapipe as mp

UDP_ADDR = ("127.0.0.1", 5005)
SEND_SCHEMA = "pose_v2"   # cambiar a "pose_v1" para compatibilidad total con el receptor viejo

# None = usar webcam. Si le pones una ruta, el avatar imita ese video.
VIDEO_SOURCE = None
LOOP_VIDEO = True        # al terminar el video, volver al inicio
VIDEO_FPS_LIMIT = True   # reproducir a la velocidad real del video

# --- Parametros One Euro (los pide la "mutacion" en vivo: cutoff / beta) ---
MIN_CUTOFF = 1.0   # menor = mas suave (mas lag en reposo)
BETA = 0.05        # mayor = menos lag al moverse rapido
D_CUTOFF = 1.0


class OneEuro:
    def __init__(self, min_cutoff=MIN_CUTOFF, beta=BETA, d_cutoff=D_CUTOFF):
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.reset()

    def reset(self):
        """Llamar cuando una mano aparece de nuevo: evita un salto del filtro."""
        self.t = self.x = None
        self.dx = 0.0

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t):
        if self.t is None:
            self.t, self.x = t, x
            return x
        dt = max(t - self.t, 1e-6)
        dx = (x - self.x) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        self.dx = a_d * dx + (1 - a_d) * self.dx
        cutoff = self.min_cutoff + self.beta * abs(self.dx)
        a = self._alpha(cutoff, dt)
        self.x = a * x + (1 - a) * self.x
        self.t = t
        return self.x


# filtros: [0] = mano izquierda, [1] = mano derecha; 21 puntos x 3 coordenadas
HAND_FILTERS = [[[OneEuro() for _ in range(3)] for _ in range(21)] for _ in range(2)]
HAND_SEEN = [False, False]


def img_dist(a, b):
    """Distancia en coordenadas de imagen normalizadas [0,1]."""
    return (a.x - b.x) ** 2 + (a.y - b.y) ** 2


def assign_hands(res_hands, res_pose):
    """
    Devuelve [mano_izq, mano_der] con world_landmarks o None.
    NO nos fiemos de handedness: en imagenes no espejadas viene invertida.
    Asignamos cada mano a la muneca del pose mas cercana (15=izq, 16=der).
    """
    slots = [None, None]
    if not res_hands or not res_hands.multi_hand_world_landmarks:
        return slots
    pose_lms = res_pose.pose_landmarks.landmark if (res_pose and res_pose.pose_landmarks) else None
    for i, wl in enumerate(res_hands.multi_hand_world_landmarks):
        if pose_lms:
            wrist = res_hands.multi_hand_landmarks[i].landmark[0]
            slot = 0 if img_dist(wrist, pose_lms[15]) <= img_dist(wrist, pose_lms[16]) else 1
        else:
            # fallback: solo si no hay pose. (La etiqueta puede estar invertida.)
            label = res_hands.multi_handedness[i].classification[0].label
            slot = 0 if label == "Left" else 1
        slots[slot] = wl
    return slots


def in_image(lm):
    """El punto esta dentro del encuadre (coordenadas normalizadas [0,1])."""
    return lm is not None and 0.0 <= lm.x <= 1.0 and 0.0 <= lm.y <= 1.0


def filter_hand(slot, world_lms, t, img_lms=None):
    # Fuera de encuadre -> visibilidad 0; el receptor ignora ese punto.
    visible = in_image(img_lms.landmark[0]) if img_lms else True
    out = []
    for i, lm in enumerate(world_lms.landmark):
        f = HAND_FILTERS[slot][i]
        vis = getattr(lm, "visibility", 1.0) if visible else 0.0
        out.append([round(f[0](lm.x, t), 4), round(f[1](lm.y, t), 4),
                    round(f[2](lm.z, t), 4), round(vis, 3)])
    return out


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    filters = [[OneEuro() for _ in range(3)] for _ in range(33)]
    pose = mp.solutions.pose.Pose(model_complexity=1, smooth_landmarks=True,
                                  min_detection_confidence=0.5, min_tracking_confidence=0.5)
    hands = mp.solutions.hands.Hands(static_image_mode=False, max_num_hands=2,
                                    model_complexity=1, min_detection_confidence=0.5,
                                    min_tracking_confidence=0.5)
    cap = cv2.VideoCapture(VIDEO_SOURCE if VIDEO_SOURCE else 0)
    src_fps = cap.get(cv2.CAP_PROP_FPS) if VIDEO_SOURCE else 0.0
    next_time = time.time()
    seq = 0
    while cap.isOpened():
        if VIDEO_SOURCE and VIDEO_FPS_LIMIT and src_fps > 0:
            wait = next_time - time.time()
            if wait > 0:
                time.sleep(wait)
            else:
                next_time = time.time()
            next_time += 1.0 / src_fps
        ok, frame = cap.read()
        if not ok and VIDEO_SOURCE and LOOP_VIDEO:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            next_time = time.time()
            continue
        if not ok:
            break
        if VIDEO_SOURCE:
            cv2.putText(frame, "MODO VIDEO - imitando", (10, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
        t = time.time()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res_pose = pose.process(rgb)
        res_hands = hands.process(rgb)

        lms, frame_flags = [], []
        if res_pose.pose_world_landmarks:
            img = res_pose.pose_landmarks.landmark if res_pose.pose_landmarks else None
            for i, lm in enumerate(res_pose.pose_world_landmarks.landmark):
                f = filters[i]
                seen = in_image(img[i]) if img else True
                frame_flags.append(seen)
                vis = lm.visibility if seen else 0.0
                lms.append([round(f[0](lm.x, t), 4), round(f[1](lm.y, t), 4),
                            round(f[2](lm.z, t), 4), round(vis, 3)])

        if lms:
            hand_slots = assign_hands(res_hands, res_pose)
            img_by_slot = [None, None]
            if res_hands and res_hands.multi_hand_world_landmarks:
                for i, wl in enumerate(res_hands.multi_hand_world_landmarks):
                    for slot in (0, 1):
                        if hand_slots[slot] is wl:
                            img_by_slot[slot] = res_hands.multi_hand_landmarks[i]
            filtered = []
            for slot, wl in enumerate(hand_slots):
                if wl is None:
                    # mano perdida: reinicia el filtro para no dar un salto al reaparecer
                    if HAND_SEEN[slot]:
                        for f in HAND_FILTERS[slot]:
                            for e in f:
                                e.reset()
                    HAND_SEEN[slot] = False
                    filtered.append(None)
                else:
                    HAND_SEEN[slot] = True
                    filtered.append(filter_hand(slot, wl, t, img_by_slot[slot]))

            pkt = {"schema": SEND_SCHEMA, "seq": seq, "t": t, "landmarks": lms,
                   "in_frame": frame_flags}
            if SEND_SCHEMA == "pose_v2":
                pkt["left_hand"] = filtered[0]
                pkt["right_hand"] = filtered[1]
            sock.sendto(json.dumps(pkt, separators=(",", ":")).encode(), UDP_ADDR)
            seq += 1

        if res_pose.pose_landmarks:
            mp.solutions.drawing_utils.draw_landmarks(
                frame, res_pose.pose_landmarks, mp.solutions.pose.POSE_CONNECTIONS)
        if res_hands.multi_hand_landmarks:
            for hl in res_hands.multi_hand_landmarks:
                mp.solutions.drawing_utils.draw_landmarks(
                    frame, hl, mp.solutions.hands.HAND_CONNECTIONS)
        cv2.imshow("Teleop - q para salir", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cap.release()
    hands.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
