using UnityEngine;

namespace OESCanada.Environment
{
    /// <summary>
    /// HDRP weather director: fog, rain, storms triggered by wrong answers from the API.
    /// </summary>
    public class WeatherDirector : MonoBehaviour
    {
        [Range(0f, 1f)] public float fogDensity = 0.35f;
        [Range(0f, 1f)] public float rainIntensity;
        [Range(0f, 1f)] public float stormIntensity;
        public ParticleSystem rainParticles;
        public ParticleSystem stormParticles;
        public Light sunLight;

        public void ApplyHazard(string eventType, float severity, float durationSeconds)
        {
            switch (eventType)
            {
                case "storm":
                    stormIntensity = severity;
                    fogDensity = Mathf.Clamp(fogDensity + 0.2f, 0f, 1f);
                    if (stormParticles) stormParticles.Play();
                    break;
                case "wildlife_attack":
                    fogDensity = Mathf.Clamp(fogDensity + 0.1f, 0f, 1f);
                    break;
                default:
                    rainIntensity = Mathf.Clamp(rainIntensity + 0.15f, 0f, 1f);
                    if (rainParticles) rainParticles.Play();
                    break;
            }
            RenderSettings.fogDensity = fogDensity;
            if (durationSeconds > 0f)
            {
                Invoke(nameof(CalmWeather), durationSeconds);
            }
        }

        public void ApplyReward(string eventType)
        {
            if (eventType == "speed_boost" && sunLight)
            {
                sunLight.intensity = Mathf.Min(sunLight.intensity + 0.3f, 2.5f);
            }
            fogDensity = Mathf.Max(fogDensity - 0.08f, 0.15f);
            RenderSettings.fogDensity = fogDensity;
        }

        private void CalmWeather()
        {
            stormIntensity = 0f;
            rainIntensity = 0f;
            fogDensity = 0.35f;
            RenderSettings.fogDensity = fogDensity;
            if (stormParticles) stormParticles.Stop();
            if (rainParticles) rainParticles.Stop();
        }
    }
}
