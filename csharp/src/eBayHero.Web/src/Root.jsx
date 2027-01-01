import App from './App.jsx';
import OAuthCallback from './components/OAuthCallback.jsx';

export default function Root() {
  const path = window.location.pathname;
  if (path === '/oauth-callback') {
    return (
      <OAuthCallback
        onSuccess={() => console.log('[eBayHero] OAuth success')}
        onError={(e) => console.error('[eBayHero] OAuth error:', e)}
      />
    );
  }
  return <App />;
}
