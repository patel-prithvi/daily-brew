import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <section className="space-y-3">
      <h1 className="text-2xl font-semibold">404 - Page Not Found</h1>
      <p className="text-sm text-gray-600">
        The page you requested does not exist.
      </p>
      <Link to="/" className="inline-block text-sm underline">
        Return to Home
      </Link>
    </section>
  )
}
