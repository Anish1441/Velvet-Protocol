"use client";
import { motion } from "framer-motion";
import { RoomObject } from "../../lib/roomTypes";

interface Props {
  object: RoomObject;
  found: boolean;
  onClick: () => void;
}

export default function RoomObjectButton({ object, found, onClick }: Props) {
  return (
    <motion.button
      type="button"
      aria-label={object.label}
      onClick={onClick}
      whileHover={{ scale: 1.08 }}
      whileTap={{ scale: 0.97 }}
      className={`group absolute rounded-md border-2 bg-black/30 transition-shadow focus:outline-none focus-visible:ring-2 focus-visible:ring-brass hover:border-brass hover:shadow-[0_0_20px_rgba(181,166,66,0.7)] ${
        found ? "border-brass/80" : "border-brass/30"
      }`}
      style={{
        left: `${object.x}%`,
        top: `${object.y}%`,
        width: `${object.width}%`,
        height: `${object.height}%`,
      }}
    >
      <span className="pointer-events-none flex h-full w-full items-center justify-center px-1 text-center font-body text-xs text-brass/60 group-hover:text-brass">
        {object.label}
        {found ? " ✓" : ""}
      </span>
    </motion.button>
  );
}