import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router";
import { apiFetch } from "../api.js";
import { getToken } from "../auth/session.js";
import AccountBar from "../auth/AccountBar.jsx";
import PostForm from "./PostForm.jsx";
import PostCard from "./PostCard.jsx";
import "./posts.css";

export default function FeedPage() {
  const [posts, setPosts] = useState([]);
  const [communities, setCommunities] = useState([]);
  const [currentUser, setCurrentUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [communityError, setCommunityError] = useState("");

  const token = getToken();

  useEffect(() => {
    if (!token) return;

    let cancelled = false;

    async function loadPosts() {
      try {
        const data = await apiFetch("/posts");

        if (!cancelled) {
          setPosts(data);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    async function loadCommunities() {
      try {
        const data = await apiFetch("/posts/available-communities");

        if (!cancelled) {
          setCommunities(data);
        }
      } catch (err) {
        if (!cancelled) {
          setCommunityError(err.message);
        }
      }
    }

    async function loadCurrentUser() {
      try {
        const user = await apiFetch("/auth/me");

        if (!cancelled) {
          setCurrentUser(user);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message);
        }
      }
    }

    loadPosts();
    loadCommunities();
    loadCurrentUser();

    return () => {
      cancelled = true;
    };
  }, [token]);

  function handlePublished(post) {
    setPosts((previous) => [post, ...previous.filter((item) => item.post_id !== post.post_id)]);
  }

  function handleUpdated(updatedPost) {
    setPosts((previous) =>
      previous.map((post) => (post.post_id === updatedPost.post_id ? updatedPost : post)),
    );
  }

  function handleDeleted(postId) {
    setPosts((previous) => previous.filter((post) => post.post_id !== postId));
  }

  if (!token) {
    return <Navigate to="/login" replace />;
  }

  return (
    <main className="feed-page">
      <AccountBar />

      <header className="feed-header">
        <h1>Sila — Campus Feed</h1>

        <nav className="feed-nav">
          <Link to="/">Home</Link>
          <Link to="/feed">Feed</Link>
          <Link to="/communities">Communities</Link>
        </nav>
      </header>

      {communityError && (
        <p className="post-error" role="alert">
          Could not load communities: {communityError}
        </p>
      )}

      <PostForm onPublished={handlePublished} communities={communities} />

      <h2>Latest posts</h2>

      {loading && <p>Loading posts...</p>}

      {error && (
        <p className="post-error" role="alert">
          {error}
        </p>
      )}

      {!loading && !error && posts.length === 0 && (
        <div className="feed-empty">
          <h3>No posts yet</h3>
          <p>Be the first to share something with your university!</p>
        </div>
      )}

      <section className="feed-posts" aria-label="Latest posts">
        {posts.map((post) => (
          <PostCard
            key={post.post_id}
            post={post}
            currentUser={currentUser}
            onUpdated={handleUpdated}
            onDeleted={handleDeleted}
          />
        ))}
      </section>
    </main>
  );
}
