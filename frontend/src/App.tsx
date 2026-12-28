import { onAuthStateChanged, type User } from 'firebase/auth'
import { useEffect, useState } from 'react'
import { SignInForm } from '@/components/auth/sign-in-form'
import { SignedIn } from '@/components/auth/signed-in'
import { auth } from '@/lib/firebase'

export default function App() {
  // undefined until Firebase has checked for a saved sign-in, so the form does not flash on every reload
  const [user, setUser] = useState<User | null | undefined>(undefined)

  // onAuthStateChanged returns its own unsubscribe function, which React calls on unmount
  useEffect(() => onAuthStateChanged(auth, setUser), [])

  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center gap-6 p-6">
      <h1 className="text-2xl font-semibold">Project template</h1>
      {user === null && <SignInForm />}
      {user && <SignedIn />}
    </main>
  )
}
