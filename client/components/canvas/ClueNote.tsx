"use client";
import { motion } from "framer-motion";

interface Props {
  title: string;
  text: string;
  onClose: () => void;
}

export default function ClueNote({ title, text, onClose }: Props) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 12 }}
      className="absolute inset-x-0 bottom-4 z-20 mx-auto w-[85%] max-w-md rounded-lg border border-brass/60 bg-obsidian/95 p-4 text-ivory shadow-xl"
    >
      <h3 className="mb-1 font-gothic text-lg text-brass">{title}</h3>
      <p className="mb-3 font-body text-base leading-relaxed">{text}</p>
      <button
        type="button"
        onClick={onClose}
        className="rounded border border-brass px-3 py-1 text-sm text-brass hover:bg-brass hover:text-obsidian"
      >
        Close
      </button>
    </motion.div>
  );
}