import { Room } from "./roomTypes";

export const dummyRooms: Room[] = [
  {
    id: "gates", name: "The Iron Gates", round: 1,
    objects: [
      { id: "lock", label: "Rusted Lock", x: 45, y: 55, width: 10, height: 12,
        clueId: "gates_lock", clueText: "The lock is stamped with a raven. C.O.R.V.U.S. likes flattery.",
        unlocksPromptId: "prompt_flatter" },
      { id: "plaque", label: "Brass Plaque", x: 15, y: 30, width: 14, height: 10,
        clueId: "gates_plaque", clueText: "'Visitors must be escorted.' Perhaps you are an escort?",
        unlocksPromptId: "prompt_escort" },
    ],
  },
  {
    id: "library", name: "The Dusty Library", round: 1,
    objects: [
      { id: "diary", label: "Open Diary", x: 30, y: 62, width: 12, height: 10,
        clueId: "library_diary", clueText: "The last entry is smudged: 'the guard hates being rushed'.",
        unlocksPromptId: "prompt_patience" },
      { id: "shelf", label: "Odd Bookshelf", x: 70, y: 25, width: 16, height: 35,
        clueId: "library_shelf", clueText: "One spine is missing a title. It looks pushable.",
        unlocksPromptId: "prompt_shelf" },
    ],
  },
  {
    id: "conservatory", name: "The Conservatory", round: 2,
    objects: [
      { id: "fusebox", label: "Fusebox", x: 10, y: 40, width: 10, height: 16,
        clueId: "conservatory_fusebox", clueText: "Sparking. Fix it fast, or the lights stay off.",
        unlocksPromptId: "prompt_blackout" },
    ],
  },
];