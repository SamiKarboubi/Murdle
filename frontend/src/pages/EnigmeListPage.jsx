import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getEnigmes } from "../api/enigmes";
import JoinBox from "../components/JoinBox";

export default function EnigmeListPage() {
    const [enigmes, setEnigmes] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(false);
    const [attempt, setAttempt] = useState(0);

    useEffect(() => {
        let cancelled = false;
        getEnigmes()
            .then(data => !cancelled && setEnigmes(data))
            .catch(() => !cancelled && setError(true))
            .finally(() => !cancelled && setLoading(false));
        return () => {
            cancelled = true;
        };
    }, [attempt]);

    function retry() {
        setLoading(true);
        setError(false);
        setAttempt(a => a + 1);
    }

    return (
        <div className="enigme-list-page">
            <h1 className="enigme-list-title">Choose a Case</h1>

            {loading && <p className="loading-text">Loading...</p>}

            {error && (
                <div className="notice-page">
                    <p className="notice-text">The case archives are locked right now (the server did not answer).</p>
                    <button className="join-button" onClick={retry}>Try again</button>
                </div>
            )}

            {!loading && !error && enigmes.length === 0 && (
                <p className="notice-text">No cases yet. Add one in the Django admin, or run <code>python manage.py seed_demo</code>.</p>
            )}

            <ul className="enigme-list">
                {enigmes.map((e, index) => (
                    <li key={e.id} className="enigme-item">
                        <span className="dot">•</span>
                        <Link to={`/enigme/${e.id}`}>
                            <span className="enigme-item-number">CASE #{String(index + 1).padStart(2, "0")}</span>
                            <span className="enigme-item-title">{e.title}</span>
                            {e.teaser && <span className="enigme-item-teaser">{e.teaser}</span>}
                        </Link>
                    </li>
                ))}
            </ul>

            <h2 className="home-subtitle">Already have a code from a friend?</h2>
            <JoinBox />
        </div>
    );
}
