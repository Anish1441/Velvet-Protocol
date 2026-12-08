"use client";
import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

const DURATION_MS = 2500;
const TARGET = 5;

interface Props {
  open: boolean;
  onSuccess: () => void;
  onFail: () => void;
}

export default function FuseboxTap({ open, onSuccess, onFail }: Props) {
  const [count, setCount] = useState(0);
  const [remaining, setRemaining] = useState(DURATION_MS);
  const done = useRef(false);
  const successRef = useRef(onSuccess);
  const failRef = useRef(onFail);
  successRef.current = onSuccess;
  failRef.current = onFail;

  // every time it opens: reset everything and start the timer
  useEffect(() => {
    if (!open) return;
    setCount(0);
    setRemaining(DURATION_MS);
    done.current = false;
    const start = Date.now();
    const id = setInterval(() => {
      if (done.current) {
        clearInterval(id);
        return;
      }
      const left = DURATION_MS - (Date.now() - start);
      if (left <= 0) {
        clearInterval(id);
        setRemaining(0);
        done.current = true;
        failRef.current();
      } else {
        setRemaining(left);
      }
    }, 50);
    return () => clearInterval(id);
  }, [open]);

  const tap = () => {
    if (done.current) return;
    const next = count + 1;
    setCount(next);
    if (next >= TARGET) {
      done.current = true;
      successRef.current();
    }
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
        >
          <div className="w-80 rounded-xl border border-brass bg-obsidian p-6 text-center text-ivory shadow-2xl">
            <h3 className="mb-1 font-gothic text-xl text-brass">Fusebox Tap</h3>
            <p className="mb-4 font-body text-base">
              Tap {TARGET} times before time runs out!
            </p>
            <div className="mb-4 h-3 w-full overflow-hidden rounded bg-velvet/40">
              <div
                className="h-full bg-brass"
                style={{ width: `${(remaining / DURATION_MS) * 100}%` }}
              />
            </div>
            <p className="mb-4 font-gothic text-3xl text-ivory">
              {count} / {TARGET}
            </p>
            <motion.button
              type="button"
              onClick={tap}
              whileTap={{ scale: 0.9 }}
              className="w-full rounded-lg bg-crimson py-4 font-gothic text-xl text-ivory hover:bg-red-800"
            >
              TAP!
            </motion.button>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}