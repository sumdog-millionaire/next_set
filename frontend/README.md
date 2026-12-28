# frontend/

A web app built with Vite, React, TypeScript, Tailwind CSS and shadcn/ui. The template ships a sign-in page that proves the frontend and the backend agree on who the user is.

- `src/App.tsx`: the first screen.
- `src/components/ui/`: shadcn components, added with `npx shadcn@latest add <name>`.
- `src/components/<feature>/`: components for one feature, built from those.
- `src/lib/`: the API client (`api.ts`) and Firebase setup (`firebase.ts`).
- `src/index.css`: the theme. Colours, fonts and spacing are variables here, never values inside a component.
- `tests/e2e/`: browser tests.

## Rules

- Look for a shadcn component before writing one.
- Call the backend through `apiFetch`, which adds the user's token.
- If the repo has a `DESIGN.md`, read it before changing how a screen looks.
- Write a short `/** */` comment on each component and helper: what it shows or does, what goes in and what comes out.

## When the project is not a web app

The backend stays the same: any frontend signs in with Firebase and sends the token to the API. Agree the choice with the user first.

| Project | Frontend |
|---|---|
| Web app or internal tool | This one |
| Public site that must rank in search | Next.js with shadcn, in place of this folder |
| Desktop app | This one, wrapped with Tauri, or Electron when it needs Node.js |
| Mobile app | Expo (React Native), in place of this folder |
| No screens | Delete this folder and the frontend lines in the `Makefile` |
