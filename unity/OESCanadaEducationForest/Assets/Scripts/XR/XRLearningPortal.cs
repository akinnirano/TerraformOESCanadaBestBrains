using UnityEngine;

namespace OESCanada.XR
{
    /// <summary>
    /// XR holographic STEM learning panel anchored in MR/VR sessions.
    /// </summary>
    public class XRLearningPortal : MonoBehaviour
    {
        public Canvas hologramCanvas;
        public float followDistance = 1.6f;
        public Transform xrCamera;

        private void LateUpdate()
        {
            if (xrCamera == null || hologramCanvas == null) return;
            var target = xrCamera.position + xrCamera.forward * followDistance;
            hologramCanvas.transform.position = Vector3.Lerp(hologramCanvas.transform.position, target, Time.deltaTime * 4f);
            hologramCanvas.transform.rotation = Quaternion.LookRotation(hologramCanvas.transform.position - xrCamera.position);
        }

        public void ShowQuestion(string prompt)
        {
            if (hologramCanvas != null)
            {
                hologramCanvas.gameObject.SetActive(true);
            }
            Debug.Log($"XR hologram question: {prompt}");
        }
    }
}
