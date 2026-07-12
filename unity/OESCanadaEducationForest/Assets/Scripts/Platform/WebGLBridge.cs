using System.Collections;
using UnityEngine;
using OESCanada.Networking;

namespace OESCanada.Platform
{
    /// <summary>
    /// Bridges Unity WebGL builds with the React web portal (SendMessage / jslib hooks).
    /// </summary>
    public class WebGLBridge : MonoBehaviour
    {
        public OESApiClient apiClient;

        public void NotifyPortalReady()
        {
#if UNITY_WEBGL && !UNITY_EDITOR
            Application.ExternalCall("oesUnityReady");
#endif
            Debug.Log("OESCanada Unity WebGL bridge ready.");
        }

        public void SetApiBaseUrl(string url)
        {
            if (apiClient != null)
            {
                apiClient.apiBaseUrl = url;
            }
        }

        public void SetPlayerContext(string playerId, string sessionId)
        {
            if (apiClient == null) return;
            apiClient.playerId = playerId;
            apiClient.sessionId = sessionId;
        }
    }
}
