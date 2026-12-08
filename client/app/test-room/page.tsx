"use client";
import { useState } from "react";
import RoomStage from "../../components/canvas/RoomStage";
import FuseboxTap from "../../components/minigames/FuseboxTap";
import { dummyRooms } from "../../lib/dummyRooms";

export default function TestRoomPage() {
  const [roomIdx, setRoomIdx] = useState(0);
  const [gameOpen, setGameOpen] = useState(false);
  const [log, setLog] = useState<string[]>([]);
  const add = (msg: string) => setLog((l) => [msg, ...l].slice(0, 8));

  return (
    <main className="flex min-h-screen flex-col items-center gap-4 bg-obsidian p-6 text-ivory">
      <div className="flex flex-wrap items-center gap-2">
        {dummyRooms.map((r, i) => (
          <button
            key={r.id}
            onClick={() => setRoomIdx(i)}
            className={`rounded border px-3 py-1 ${
              i === roomIdx ? "border-brass bg-velvet" : "border-brass/30"
            }`}
          >
            {r.name}
          </button>
        ))}
        <button
          onClick={() => setGameOpen(true)}
          className="rounded border border-crimson bg-crimson px-3 py-1 text-ivory hover:bg-red-800"
        >
          Launch mini-game
        </button>
      </div>

      <RoomStage
        room={dummyRooms[roomIdx]}
        onClueUnlocked={(clueId, promptId) =>
          add(`Clue unlocked: ${clueId} -> ${promptId}`)
        }
      />

      <FuseboxTap
        open={gameOpen}
        onSuccess={() => {
          add("Mini-game: WIN");
          setGameOpen(false);
        }}
        onFail={() => {
          add("Mini-game: FAIL");
          setGameOpen(false);
        }}
      />

      <div className="w-full max-w-4xl rounded border border-brass/30 p-3 text-sm">
        <p className="mb-1 text-brass">Event log</p>
        {log.map((l, i) => (
          <p key={i}>{l}</p>
        ))}
      </div>
    </main>
  );
}