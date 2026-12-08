"use client";
import { useEffect, useState } from "react";
import { AnimatePresence } from "framer-motion";
import { Room, RoomObject } from "../../lib/roomTypes";
import RoomObjectButton from "./RoomObjectButton";
import ClueNote from "./ClueNote";

interface Props {
  room: Room;
  onClueUnlocked: (clueId: string, promptId: string) => void;
}

export default function RoomStage({ room, onClueUnlocked }: Props) {
  const [found, setFound] = useState<Set<string>>(new Set());
  const [active, setActive] = useState<RoomObject | null>(null);

  // close any open note when the room changes
  useEffect(() => {
    setActive(null);
  }, [room.id]);

  const handleClick = (obj: RoomObject) => {
    setActive(obj);
    if (!found.has(obj.clueId)) {
      setFound(new Set(found).add(obj.clueId));
      onClueUnlocked(obj.clueId, obj.unlocksPromptId); // fires once per clue
    }
  };

  return (
    <div
      className="relative aspect-video w-full max-w-4xl overflow-hidden rounded-xl border border-brass/40 bg-gradient-to-b from-velvet/30 via-obsidian to-black"
      style={
        room.background
          ? { backgroundImage: `url(${room.background})`, backgroundSize: "cover" }
          : undefined
      }
    >
      <div className="absolute left-0 top-0 z-10 flex w-full items-center justify-between p-3">
        <h2 className="font-gothic text-xl text-brass">{room.name}</h2>
        <span className="rounded-full border border-crimson bg-crimson/20 px-3 py-1 text-xs text-ivory">
          Round {room.round}
        </span>
      </div>

      {/* dark vignette edge */}
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_40%,rgba(0,0,0,0.85)_100%)]" />

      {room.objects.map((obj) => (
        <RoomObjectButton
          key={obj.id}
          object={obj}
          found={found.has(obj.clueId)}
          onClick={() => handleClick(obj)}
        />
      ))}

      <AnimatePresence>
        {active && (
          <ClueNote
            key={active.id}
            title={active.label}
            text={active.clueText}
            onClose={() => setActive(null)}
          />
        )}
      </AnimatePresence>
    </div>
  );
}