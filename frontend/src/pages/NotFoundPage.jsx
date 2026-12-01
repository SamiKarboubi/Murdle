import { Link } from "react-router-dom";

export default function NotFoundPage() {
    return (
        <div className="notice-page">
            <h1 className="enigme-list-title">404</h1>
            <p className="notice-text">This page was found dead in the library. No suspects, no motive.</p>
            <Link to="/" className="join-button">Back to the cases</Link>
        </div>
    );
}
