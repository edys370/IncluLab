"""Ejecución de escenarios en estación Jetson con OpenCV + MediaPipe >= 15 fps (RF-19..RF-25, RNF-13)."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

from app.agente_estacion.mediciones import MedicionesPayload
from app.agente_estacion.parada import ParadaEmergenciaController


@dataclass(frozen=True)
class EscenarioConfig:
    """Configuración de escenario recibida desde el backend para ejecución."""

    ejecucion_id: str
    caso_id: str
    escenario_id: str
    duracion_seg: int
    consentimiento_video: bool = False
    instrucciones: Dict[str, Any] = field(default_factory=dict)
    reglas_seguridad: Dict[str, Any] = field(default_factory=dict)
    camera_index: int = 0
    video_output_dir: str = "/tmp/inclulab_videos"


@dataclass(frozen=True)
class EscenarioResultado:
    """Resultado de la ejecución del escenario en la estación."""

    ejecucion_id: str
    estado: str
    mediciones: MedicionesPayload
    video_path: Optional[str] = None


class EscenarioRunner:
    """Ejecuta un escenario capturando frames con OpenCV+MediaPipe y respetando parada y consentimiento."""

    TARGET_MIN_FPS = 15.0

    def __init__(self, parada_controller: ParadaEmergenciaController) -> None:
        self.parada_controller = parada_controller

    def ejecutar(self, config: EscenarioConfig) -> EscenarioResultado:
        """Ejecuta el bucle de captura verificando parada de emergencia en cada frame."""
        self.parada_controller.reset()

        try:
            import cv2  # type: ignore
        except ImportError:
            return self._ejecutar_modo_manual_sin_hardware(config)

        cap = cv2.VideoCapture(config.camera_index)
        if not cap.isOpened():
            return self._ejecutar_modo_manual_sin_hardware(config)

        writer = None
        video_path: Optional[str] = None
        if config.consentimiento_video:
            out_dir = Path(config.video_output_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            video_path = str(out_dir / f"{config.ejecucion_id}.mp4")
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(video_path, fourcc, self.TARGET_MIN_FPS, (width, height))

        pose_estimator = self._init_mediapipe_pose()
        frames = 0
        start_ts = time.perf_counter()
        detenido = False

        try:
            while (time.perf_counter() - start_ts) < config.duracion_seg:
                if self.parada_controller.detenida:
                    detenido = True
                    break

                ok, frame = cap.read()
                if not ok:
                    break

                if pose_estimator is not None:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pose_estimator.process(rgb)

                if writer is not None:
                    writer.write(frame)

                frames += 1
        finally:
            cap.release()
            if writer is not None:
                writer.release()
            if pose_estimator is not None and hasattr(pose_estimator, "close"):
                pose_estimator.close()

        elapsed = max(time.perf_counter() - start_ts, 0.001)
        fps = round(frames / elapsed, 2)

        mediciones = MedicionesPayload(
            ejecucion_id=config.ejecucion_id,
            fps_promedio=fps,
            frames_procesados=frames,
            duracion_real_seg=round(elapsed, 3),
            modo_manual=False,
        )
        return EscenarioResultado(
            ejecucion_id=config.ejecucion_id,
            estado="detenida" if detenido else "completada",
            mediciones=mediciones,
            video_path=video_path,
        )

    @staticmethod
    def _init_mediapipe_pose() -> Any:
        try:
            import mediapipe as mp  # type: ignore

            return mp.solutions.pose.Pose(
                static_image_mode=False,
                model_complexity=0,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5,
            )
        except Exception:  # noqa: BLE001
            return None

    @staticmethod
    def _ejecutar_modo_manual_sin_hardware(config: EscenarioConfig) -> EscenarioResultado:
        """Fallback seguro (RNF-15) cuando no hay cámara o dependencias de visión disponibles."""
        mediciones = MedicionesPayload(
            ejecucion_id=config.ejecucion_id,
            fps_promedio=0.0,
            frames_procesados=0,
            duracion_real_seg=0.0,
            modo_manual=True,
        )
        return EscenarioResultado(
            ejecucion_id=config.ejecucion_id,
            estado="detenida",
            mediciones=mediciones,
            video_path=None,
        )
