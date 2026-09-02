// Заглушки Unity API — рівно те, чим користуються наші скрипти.
// Потрібні лише щоб компілятор перевірив синтаксис і типи; у самій Unity
// цей файл не використовується.
using System;
using System.Collections.Generic;

namespace UnityEngine {
  public struct Vector2 { public float x,y; public Vector2(float a,float b){x=a;y=b;}
    public static float Distance(Vector2 a,Vector2 b)=>0; }
  public struct Vector3 { public float x,y,z; public Vector3(float a,float b,float c=0){x=a;y=b;z=c;}
    public static Vector3 one => new Vector3(1,1,1);
    public static Vector3 zero => new Vector3(0,0,0);
    public static Vector3 operator +(Vector3 a,Vector3 b)=>new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);
    public static Vector3 operator -(Vector3 a,Vector3 b)=>new Vector3(a.x-b.x,a.y-b.y,a.z-b.z);
    public static Vector3 operator *(Vector3 a,float f)=>new Vector3(a.x*f,a.y*f,a.z*f); }
  public struct Vector3Int { public int x,y,z; public Vector3Int(int a,int b,int c){x=a;y=b;z=c;} }
  public struct Rect { public Rect(float a,float b,float c,float d){x=a;y=b;width=c;height=d;}
    public float x,y,width,height; }
  public struct Color { public Color(float r,float g,float b,float a){this.a=a;} public float a; }
  public struct Color32 { public Color32(byte r,byte g,byte b,byte a){}
    public static implicit operator Color(Color32 c)=>new Color(0,0,0,0); }
  public struct Quaternion { public static Quaternion Euler(float x,float y,float z)=>default;
    public static Vector3 operator *(Quaternion q,Vector3 v)=>v; }
  public static class Mathf {
    public static int Clamp(int v,int a,int b)=>v;
    public static int Max(int a,int b)=>a;
    public static float Min(float a,float b)=>a;
    public static float Abs(float f)=>f;
    public static float Sqrt(float f)=>f;
    public static float Sin(float f)=>f;
    public static float Round(float f)=>f;
    public static int FloorToInt(float f)=>0;
    public static int RoundToInt(float f)=>0; }
  public class Object { public string name;
    public static void DestroyImmediate(Object o){}
    
    public static bool operator ==(Object a,Object b)=>false;
    public static bool operator !=(Object a,Object b)=>true;
    public override bool Equals(object o)=>false;
    public override int GetHashCode()=>0; }
  public class Component : Object { public Transform transform; public GameObject gameObject;
    public T GetComponent<T>() where T : Component => null;
    public T AddComponent<T>() where T : Component, new() => new T(); }
  public class Transform : Component {
    public Vector3 position;
    public Vector3 localPosition; public Vector3 localScale; public Quaternion localRotation;
    public void SetParent(Transform t){} }
  public class GameObject : Object {
    public GameObject(){} public GameObject(string n){}
    public Transform transform;
    public T GetComponent<T>() where T : Component => null;
    public T AddComponent<T>() where T : Component, new() => new T(); }
  public class ScriptableObject : Object {
    public static T CreateInstance<T>() where T : ScriptableObject, new() => new T(); }
  public static class Debug {
    public static void Log(object o){} public static void LogWarning(object o){}
    public static void LogError(object o){} }
  public class Sprite : Object { public Rect textureRect; }
  public class MonoBehaviour : Component {}
  public enum TextureFormat { RGBA32 }
  public static class Time { public static float deltaTime; }
  public static class Mathf2 {}
  public class ExecuteAlways : Attribute {}
  public class HeaderAttribute : Attribute { public HeaderAttribute(string s){} }
  public struct Vector2Q {}
  public class Texture2D : Object { public int height; public int width;
    public Texture2D(int w,int h,TextureFormat f,bool m){}
    public bool LoadImage(byte[] b)=>true;
    public Color[] GetPixels(int x,int y,int w,int h)=>new Color[w*h]; }
  public class SpriteRenderer : Component { public Sprite sprite; public int sortingOrder; public bool enabled; }
  public enum CameraClearFlags { SolidColor }
  public enum TransparencySortMode { CustomAxis }
  public enum FilterMode { Point }
  public enum TextureWrapMode { Clamp }
  public enum SpriteMeshType { FullRect }
  public class Camera : Component {
    public static Camera main;
    public bool orthographic; public float orthographicSize;
    public Color backgroundColor; public CameraClearFlags clearFlags;
    public TransparencySortMode transparencySortMode; public Vector3 transparencySortAxis; }
  public static class JsonUtility { public static T FromJson<T>(string s)=>default; }
  namespace Tilemaps {
    public class TileBase : ScriptableObject {}
    public class Tile : TileBase { public Sprite sprite; }
    public class Tilemap : Component {
      public void SetTile(Vector3Int p, TileBase t){}
      public void SetTiles(Vector3Int[] p, TileBase[] t){} }
    public class TilemapRenderer : Component { public int sortingOrder; }
    public class Grid : Component { public Vector3 cellSize; }
  }
}
namespace UnityEditor {
  using UnityEngine;
  public class MenuItem : Attribute { public MenuItem(string s){} }
  public class AssetPostprocessor { public string assetPath; public AssetImporter assetImporter; }
  public struct GUID { public static GUID Generate()=>default; }
  public class AssetImporter : UnityEngine.Object {
    public static AssetImporter GetAtPath(string p)=>null;
    public void SaveAndReimport(){} }
  public enum TextureImporterType { Sprite }
  public enum SpriteImportMode { Single, Multiple }
  public enum TextureImporterCompression { Uncompressed }
  public enum TextureImporterNPOTScale { None }
  public enum SpriteAlignment { Custom }
  public class TextureImporterSettings { public SpriteMeshType spriteMeshType; public uint spriteExtrude; }
  public class TextureImporterPlatformSettings {
    public TextureImporterCompression textureCompression; public int maxTextureSize; }
  public class TextureImporter : AssetImporter {
    public TextureImporterType textureType; public float spritePixelsPerUnit;
    public FilterMode filterMode; public bool mipmapEnabled; public bool alphaIsTransparency;
    public TextureWrapMode wrapMode; public TextureImporterNPOTScale npotScale;
    public SpriteImportMode spriteImportMode;
    public void ReadTextureSettings(TextureImporterSettings s){}
    public void SetTextureSettings(TextureImporterSettings s){}
    public TextureImporterPlatformSettings GetDefaultPlatformTextureSettings()=>null;
    public void SetPlatformTextureSettings(TextureImporterPlatformSettings s){} }
  public static class AssetDatabase {
    public static string GetAssetPath(UnityEngine.Object o)=>"";
    public static string[] FindAssets(string f, string[] folders)=>new string[0];
    public static string GUIDToAssetPath(string g)=>"";
    public static UnityEngine.Object[] LoadAllAssetsAtPath(string p)=>new UnityEngine.Object[0];
    public static T LoadAssetAtPath<T>(string p) where T : UnityEngine.Object =>null;
    public static void CreateAsset(UnityEngine.Object o,string p){}
    public static bool IsValidFolder(string p)=>false;
    public static string CreateFolder(string a,string b)=>"";
    public static void StartAssetEditing(){}
    public static void StopAssetEditing(){}
    public static void ImportAsset(string p){}
    public static void Refresh(){} }
  public static class EditorUtility {
    public static string OpenFilePanel(string a,string b,string c)=>""; }
  public static class Undo { public static void RegisterCreatedObjectUndo(UnityEngine.Object o,string s){} }
  public static class Selection { public static GameObject activeGameObject; }
  public class SerializedProperty { public int intValue; public Vector3 vector3Value; }
  public class SerializedObject {
    public SerializedObject(UnityEngine.Object o){}
    public SerializedProperty FindProperty(string p)=>null;
    public bool ApplyModifiedProperties()=>true; }
  namespace U2D { namespace Sprites {
    public class SpriteRect {
      public string name; public UnityEngine.Rect rect; public Vector2 pivot;
      public SpriteAlignment alignment; public GUID spriteID; }
    public struct SpriteNameFileIdPair {
      public SpriteNameFileIdPair(string n, GUID g){} }
    public interface ISpriteNameFileIdDataProvider {
      void SetNameFileIdPairs(IEnumerable<SpriteNameFileIdPair> p); }
    public interface ISpriteEditorDataProvider {
      void InitSpriteEditorDataProvider();
      void SetSpriteRects(SpriteRect[] r);
      T GetDataProvider<T>() where T : class;
      void Apply(); }
    public class SpriteDataProviderFactories {
      public void Init(){}
      public ISpriteEditorDataProvider GetSpriteEditorDataProviderFromObject(UnityEngine.Object o)=>null; }
  } }
}

// стара система вводу
namespace UnityEngine {
  public enum KeyCode { A,D,W,S,E,LeftArrow,RightArrow,UpArrow,DownArrow,LeftShift,RightShift }
  public static class Input {
    public static bool GetKey(KeyCode k)=>false;
    public static bool GetKeyDown(KeyCode k)=>false; }
}
// нова система вводу
namespace UnityEngine.InputSystem {
  public class KeyControl { public bool isPressed; public bool wasPressedThisFrame; }
  public class Keyboard {
    public static Keyboard current;
    public KeyControl aKey, dKey, wKey, sKey, eKey;
    public KeyControl leftArrowKey, rightArrowKey, upArrowKey, downArrowKey;
    public KeyControl leftShiftKey, rightShiftKey; }
}
