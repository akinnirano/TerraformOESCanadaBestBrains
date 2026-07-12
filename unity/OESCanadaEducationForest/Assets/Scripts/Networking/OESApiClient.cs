using System;
using System.Collections;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace OESCanada.Networking
{
    [Serializable]
    public class QuestionPayload
    {
        public string id;
        public int level;
        public string subject;
        public string prompt;
        public string[] options;
        public string difficulty;
        public string source;
    }

    [Serializable]
    public class AnswerResult
    {
        public bool correct;
        public int score;
        public int speed;
        public string message;
        public string[] unlocked_powerups;
    }

    /// <summary>
    /// Connects Unity gameplay to the FastAPI OESCanada Education Forest platform.
    /// </summary>
    public class OESApiClient : MonoBehaviour
    {
        [Header("Platform API")]
        public string apiBaseUrl = "http://localhost:8000/api/v1";
        public string playerId = "unity-player";
        public string sessionId;

        public IEnumerator FetchQuestion(int level, string subject, Action<QuestionPayload> onComplete, Action<string> onError)
        {
            var url = $"{apiBaseUrl}/question/{level}/{UnityWebRequest.EscapeURL(subject)}";
            using var request = UnityWebRequest.Get(url);
            request.SetRequestHeader("Accept", "application/json");
            yield return request.SendWebRequest();
            if (request.result != UnityWebRequest.Result.Success)
            {
                onError?.Invoke(request.error);
                yield break;
            }
            var question = JsonUtility.FromJson<QuestionPayload>(request.downloadHandler.text);
            onComplete?.Invoke(question);
        }

        public IEnumerator ValidateAnswer(QuestionPayload question, string answer, Action<AnswerResult> onComplete, Action<string> onError)
        {
            var payload = new
            {
                session_id = sessionId,
                player_id = playerId,
                question_id = question.id,
                level = question.level,
                subject = question.subject,
                prompt = question.prompt,
                answer
            };
            var json = JsonUtility.ToJson(payload);
            using var request = new UnityWebRequest($"{apiBaseUrl}/answer/validate", "POST");
            request.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(json));
            request.downloadHandler = new DownloadHandlerBuffer();
            request.SetRequestHeader("Content-Type", "application/json");
            yield return request.SendWebRequest();
            if (request.result != UnityWebRequest.Result.Success)
            {
                onError?.Invoke(request.error);
                yield break;
            }
            var result = JsonUtility.FromJson<AnswerResult>(request.downloadHandler.text);
            onComplete?.Invoke(result);
        }

        public IEnumerator RequestHint(string prompt, int level, string subject, Action<string> onComplete)
        {
            var body = $"{{\"player_id\":\"{playerId}\",\"level\":{level},\"subject\":\"{subject}\",\"prompt\":\"{prompt}\"}}";
            using var request = new UnityWebRequest($"{apiBaseUrl}/tutor/hint", "POST");
            request.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(body));
            request.downloadHandler = new DownloadHandlerBuffer();
            request.SetRequestHeader("Content-Type", "application/json");
            yield return request.SendWebRequest();
            onComplete?.Invoke(request.downloadHandler.text);
        }
    }
}
