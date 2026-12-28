import { signOut } from 'firebase/auth'
import { useEffect, useState } from 'react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { apiFetch } from '@/lib/api'
import { auth } from '@/lib/firebase'

/** What the backend's /me returns; matches AuthUser in backend/shared/schemas/auth_user.py. */
type Me = { uid: string; email: string | null }

/** Shows who the backend says is signed in, so a broken token or CORS setup shows up at once. */
export function SignedIn() {
  const [me, setMe] = useState<Me | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    apiFetch<Me>('/me')
      .then(setMe)
      .catch((err: Error) => setError(err.message))
  }, [])

  return (
    <Card>
      <CardHeader>
        <CardTitle>Signed in</CardTitle>
      </CardHeader>
      <CardContent>
        {error ? (
          <Alert variant="destructive">
            <AlertTitle>The backend did not answer</AlertTitle>
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        ) : (
          <p>{me ? `The backend sees you as ${me.email ?? me.uid}` : 'Asking the backend who you are…'}</p>
        )}
      </CardContent>
      <CardFooter>
        <Button variant="outline" onClick={() => signOut(auth)}>
          Sign out
        </Button>
      </CardFooter>
    </Card>
  )
}
