using System.Collections;
using UnityEngine;
using UnityEngine.Networking;

namespace OESCanada.Networking
{
    [System.Serializable]
    public class PlayerSyncPayload
    {
        public string player_id;
        public string player_name;
        public int level;
        public int score;
        public float x;
        public float y;
        public float z;
        public string region = "forest";
    }

    /// <summary>
    /// Syncs player transforms to Redis-backed multiplayer rooms via FastAPI.
    /// </summary>
    public class MultiplayerSync : MonoBehaviour
    {
        public string apiBaseUrl = "http://localhost:8000/api/v1";
        public string roomId = "classroom-1";
        public Transform playerTransform;
        public float syncIntervalSeconds = 0.5f;

        private PlayerSyncPayload _payload = new PlayerSyncPayload();

        private void Start()
        {
            StartCoroutine(SyncLoop());
        }

        private IEnumerator SyncLoop()
        {
            while (true)
            {
                if (playerTransform != null)
                {
                    _payload.x = playerTransform.position.x;
                    _payload.y = playerTransform.position.y;
                    _payload.z = playerTransform.position.z;
                    yield return SyncPosition();
                }
                yield return new WaitForSeconds(syncIntervalSeconds);
            }
        }

        private IEnumerator SyncPosition()
        {
            var body = JsonUtility.ToJson(new
            {
                room_id = roomId,
                player = _payload
            });
            using var request = new UnityWebRequest($"{apiBaseUrl}/multiplayer/sync", "POST");
            request.uploadHandler = new UploadHandlerRaw(System.Text.Encoding.UTF8.GetBytes(body));
            request.downloadHandler = new DownloadHandlerBuffer();
            request.SetRequestHeader("Content-Type", "application/json");
            yield return request.SendWebRequest();
        }
    }
}
